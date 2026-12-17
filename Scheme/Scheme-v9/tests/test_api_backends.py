"""The SDK transport: structured output, conversations, usage, failures.

v8 drove the Codex / Claude Code CLIs and parsed their event streams; these
tests cover what replaced that — one HTTP request per turn through the provider
SDK, with the conversation held in this process.
"""
import json
from types import SimpleNamespace

import pytest

from scheme_v9.budget import Budget
from scheme_v9.llm.backends import (AnthropicAPI, ContentFlagged, InferenceError, OpenAIAPI,
                                    QuotaExhausted, TransientFailure, TOOL_NAME, classify_exception)

SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['answer'],
          'properties': {'answer': {'type': 'string'}}}
LIMITS = {'seconds': 600, 'max_llm_calls': 20, 'max_llm_input_tokens': 10_000_000}


def anthropic_reply(blocks, stop_reason='tool_use', usage=None):
    return SimpleNamespace(content=blocks, stop_reason=stop_reason,
                           usage=usage or SimpleNamespace(input_tokens=100, output_tokens=20,
                                                          cache_read_input_tokens=0, cache_creation_input_tokens=0))


def tool_block(data):
    return SimpleNamespace(type='tool_use', name=TOOL_NAME, input=data)


def text_block(text):
    return SimpleNamespace(type='text', text=text)


def openai_reply(message, finish_reason='stop', usage=None):
    return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=finish_reason)],
                           usage=usage or SimpleNamespace(prompt_tokens=100, completion_tokens=20,
                                                          prompt_tokens_details=SimpleNamespace(cached_tokens=0),
                                                          completion_tokens_details=None))


class FakeTransport:
    """Stands in for `client.messages` / `client.chat.completions`."""

    def __init__(self, replies):
        self.replies, self.requests = (list(replies), [])

    def create(self, **options):
        self.requests.append(options)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def anthropic_backend(replies, **config):
    backend = AnthropicAPI.__new__(AnthropicAPI)
    backend.config = {'model': 'm', 'timeout_seconds': 60, **config}
    backend.emu = backend.load_emulation()
    backend.budget = Budget(dict(LIMITS))
    backend.calls, backend.last_session, backend.transcripts = ([], None, {})
    backend.client = SimpleNamespace(messages=FakeTransport(replies))
    return backend


def openai_backend(replies, **config):
    backend = OpenAIAPI.__new__(OpenAIAPI)
    backend.config = {'model': 'm', 'timeout_seconds': 60, **config}
    backend.emu = backend.load_emulation()
    backend.budget = Budget(dict(LIMITS))
    backend.calls, backend.last_session, backend.transcripts = ([], None, {})
    backend.mode = backend.config.get('structured_output_mode', 'json_schema')
    backend.client = SimpleNamespace(chat=SimpleNamespace(completions=FakeTransport(replies)))
    return backend


# -- structured output ---------------------------------------------------

def test_anthropic_forced_tool_call_carries_the_answer(tmp_path):
    backend = anthropic_backend([anthropic_reply([tool_block({'answer': 'yes'})])])
    assert backend.infer('p', SCHEMA, tmp_path / 'c1') == {'answer': 'yes'}
    request = backend.client.messages.requests[0]
    assert request['tool_choice'] == {'type': 'tool', 'name': TOOL_NAME}
    assert request['tools'][0]['input_schema'] is SCHEMA
    assert 'thinking' not in request
    assert json.loads((tmp_path / 'c1' / 'response.json').read_text()) == {'answer': 'yes'}


def test_thinking_budget_swaps_the_forced_call_for_a_requested_one(tmp_path):
    backend = anthropic_backend([anthropic_reply([tool_block({'answer': 'yes'})])], thinking_budget_tokens=4096)
    backend.infer('p', SCHEMA, tmp_path / 'c1')
    request = backend.client.messages.requests[0]
    assert request['thinking'] == {'type': 'enabled', 'budget_tokens': 4096}
    assert request['tool_choice'] == {'type': 'auto'}


def test_openai_uses_strict_json_schema_then_falls_back_to_a_tool(tmp_path):
    message = SimpleNamespace(content=json.dumps({'answer': 'yes'}), tool_calls=None)
    backend = openai_backend([TypeError('response_format json_schema is not supported'), openai_reply(message)])
    assert backend.infer('p', SCHEMA, tmp_path / 'c1') == {'answer': 'yes'}
    first, second = backend.client.chat.completions.requests
    assert first['response_format']['json_schema']['schema'] is SCHEMA
    assert second['tool_choice'] == {'type': 'function', 'function': {'name': TOOL_NAME}}
    assert backend.mode == 'tool'


def test_openai_reads_a_forced_function_call(tmp_path):
    call = SimpleNamespace(function=SimpleNamespace(name=TOOL_NAME, arguments=json.dumps({'answer': 'y'})))
    message = SimpleNamespace(content='', tool_calls=[call])
    backend = openai_backend([openai_reply(message)], structured_output_mode='tool')
    assert backend.infer('p', SCHEMA, tmp_path / 'c1') == {'answer': 'y'}


# -- re-asking on unusable output ----------------------------------------

def test_unusable_output_is_re_asked_within_the_same_call(tmp_path):
    backend = anthropic_backend([anthropic_reply([text_block('here you go')], stop_reason='end_turn'),
                                 anthropic_reply([tool_block({'answer': 'ok'})])],
                                structured_output_retries=2)
    assert backend.infer('p', SCHEMA, tmp_path / 'c1') == {'answer': 'ok'}
    assert backend.calls[0]['structured_output_retries_used'] == 1
    # The correction is sent inside the same conversation, not as a new call.
    assert len(backend.calls) == 1
    assert len(backend.client.messages.requests[1]['messages']) == 3
    assert len((tmp_path / 'c1' / 'events.jsonl').read_text().strip().splitlines()) == 2


def test_output_that_misses_the_schema_is_re_asked_then_fails(tmp_path):
    backend = anthropic_backend([anthropic_reply([tool_block({'wrong': 1})]),
                                 anthropic_reply([tool_block({'wrong': 2})])],
                                structured_output_retries=1)
    with pytest.raises(InferenceError, match='structured_output_unusable'):
        backend.infer('p', SCHEMA, tmp_path / 'c1')
    assert backend.calls[0]['error_type'] == 'InferenceError'


def test_truncated_answer_is_reported_as_such(tmp_path):
    backend = anthropic_backend([anthropic_reply([text_block('{"ans')], stop_reason='max_tokens')],
                                structured_output_retries=0)
    with pytest.raises(InferenceError, match='max_tokens'):
        backend.infer('p', SCHEMA, tmp_path / 'c1')


# -- conversations -------------------------------------------------------

def test_resume_replays_the_conversation_and_keeps_its_id(tmp_path):
    backend = anthropic_backend([anthropic_reply([tool_block({'answer': 'one'})]),
                                 anthropic_reply([tool_block({'answer': 'two'})])])
    backend.infer('first', SCHEMA, tmp_path / 'c1', persist=True)
    session = backend.last_session
    backend.infer('second', SCHEMA, tmp_path / 'c2', session=session)
    assert backend.last_session == session
    sent = backend.client.messages.requests[1]['messages']
    # user(first), assistant(answer one), user(second)
    assert len(sent) == 3 and sent[0]['role'] == 'user' and sent[1]['role'] == 'assistant'
    assert 'one' in sent[1]['content'] and sent[2]['content'][-1]['text'] == 'second'


def test_fork_branches_without_sharing_later_turns(tmp_path):
    backend = anthropic_backend([anthropic_reply([tool_block({'answer': 'a'})]),
                                 anthropic_reply([tool_block({'answer': 'b'})]),
                                 anthropic_reply([tool_block({'answer': 'c'})])])
    backend.infer('first', SCHEMA, tmp_path / 'c1', persist=True)
    main = backend.last_session
    backend.infer('branch', SCHEMA, tmp_path / 'c2', session=main, fork=True, persist=True)
    branch = backend.last_session
    assert branch != main
    backend.infer('next on main', SCHEMA, tmp_path / 'c3', session=main)
    assert len(backend.transcripts[branch]) == 4   # the branch did not grow
    assert len(backend.transcripts[main]) == 4
    assert backend.client.messages.requests[2][  # the fork replayed only turn 1
        'messages'][0]['content'] == 'first'


def test_unknown_session_is_refused(tmp_path):
    backend = anthropic_backend([])
    with pytest.raises(InferenceError, match='unknown session'):
        backend.infer('p', SCHEMA, tmp_path / 'c1', session='nope')


def test_prompt_cache_marks_the_end_of_the_prefix(tmp_path):
    backend = anthropic_backend([anthropic_reply([tool_block({'answer': 'a'})])])
    backend.infer('p', SCHEMA, tmp_path / 'c1')
    blocks = backend.client.messages.requests[0]['messages'][-1]['content']
    assert blocks[-1]['cache_control'] == {'type': 'ephemeral'}

    plain = anthropic_backend([anthropic_reply([tool_block({'answer': 'a'})])], prompt_cache=False)
    plain.infer('p', SCHEMA, tmp_path / 'c2')
    assert plain.client.messages.requests[0]['messages'][-1]['content'] == 'p'


# -- usage ---------------------------------------------------------------

def test_anthropic_usage_is_normalized(tmp_path):
    usage = SimpleNamespace(input_tokens=11, output_tokens=7,
                            cache_read_input_tokens=900, cache_creation_input_tokens=5)
    backend = anthropic_backend([anthropic_reply([tool_block({'answer': 'a'})], usage=usage)])
    backend.infer('p', SCHEMA, tmp_path / 'c1')
    recorded = backend.calls[0]['usage']
    assert (recorded['input_tokens'], recorded['cached_input_tokens'],
            recorded['cache_write_input_tokens'], recorded['output_tokens']) == (11, 900, 5, 7)


def test_openai_usage_separates_cached_from_fresh_input(tmp_path):
    usage = SimpleNamespace(prompt_tokens=1000, completion_tokens=40,
                            prompt_tokens_details=SimpleNamespace(cached_tokens=900),
                            completion_tokens_details=SimpleNamespace(reasoning_tokens=12))
    message = SimpleNamespace(content=json.dumps({'answer': 'y'}), tool_calls=None)
    backend = openai_backend([openai_reply(message, usage=usage)])
    backend.infer('p', SCHEMA, tmp_path / 'c1')
    recorded = backend.calls[0]['usage']
    assert recorded['input_tokens'] == 100 and recorded['cached_input_tokens'] == 900
    assert recorded['reasoning_output_tokens'] == 12


def test_usage_over_several_attempts_is_summed(tmp_path):
    backend = anthropic_backend([anthropic_reply([text_block('nope')], stop_reason='end_turn'),
                                 anthropic_reply([tool_block({'answer': 'ok'})])])
    backend.infer('p', SCHEMA, tmp_path / 'c1')
    assert backend.calls[0]['usage']['input_tokens'] == 200


# -- failures ------------------------------------------------------------

def test_sdk_exceptions_map_to_the_shared_failure_classes():
    assert classify_exception(SimpleNamespace()) is InferenceError

    class APITimeoutError(Exception):
        pass

    class APIStatusError(Exception):
        def __init__(self, message, status_code):
            super().__init__(message)
            self.status_code = status_code

    assert classify_exception(APITimeoutError('took too long')) is TransientFailure
    assert classify_exception(APIStatusError('overloaded', 529)) is TransientFailure
    assert classify_exception(APIStatusError('rate limited', 429)) is TransientFailure
    assert classify_exception(APIStatusError('bad api key', 401)) is InferenceError
    assert classify_exception(APIStatusError('your credit balance is too low', 400)) is QuotaExhausted
    assert classify_exception(APIStatusError('content_policy_violation', 400)) is ContentFlagged


def test_transport_failure_is_classified_and_recorded(tmp_path):
    class Overloaded(Exception):
        status_code = 529

    backend = anthropic_backend([Overloaded('overloaded')])
    with pytest.raises(TransientFailure):
        backend.infer('p', SCHEMA, tmp_path / 'c1')
    assert backend.calls[0]['error_type'] == 'TransientFailure'
    assert (tmp_path / 'c1' / 'call.json').exists()


def test_budget_is_charged_once_per_call_and_corrected_from_usage(tmp_path):
    usage = SimpleNamespace(input_tokens=5, output_tokens=1,
                            cache_read_input_tokens=0, cache_creation_input_tokens=0)
    backend = anthropic_backend([anthropic_reply([tool_block({'answer': 'a'})], usage=usage)])
    backend.infer('p' * 3000, SCHEMA, tmp_path / 'c1')
    assert backend.budget.llm_calls == 1
    # The reservation is replaced by what the provider actually reported.
    assert backend.budget.llm_input_tokens == 5


# -- naming what is wrong ------------------------------------------------

ENVELOPE = {'type': 'object', 'additionalProperties': False,
            'required': ['turn', 'part', 'discover'],
            'properties': {'turn': {'type': 'string'},
                           'part': {'anyOf': [{'type': 'object', 'additionalProperties': False,
                                               'required': ['received'],
                                               'properties': {'received': {'type': 'boolean'}}},
                                              {'type': 'null'}]},
                           'discover': {'anyOf': [SCHEMA, {'type': 'null'}]}}}


def test_the_re_ask_names_the_missing_sections(tmp_path):
    """A model that drops the null sections must be told which ones."""
    good = {'turn': 'discover', 'part': None, 'discover': {'answer': 'a'}}
    backend = anthropic_backend([anthropic_reply([tool_block({'turn': 'discover', 'discover': {'answer': 'a'}})]),
                                 anthropic_reply([tool_block(good)])])
    assert backend.infer('p', ENVELOPE, tmp_path / 'c1') == good
    correction = backend.client.messages.requests[1]['messages'][-1]['content'][-1]['text']
    assert "'part'" in correction and 'null' in correction


def test_the_re_ask_names_a_nested_missing_field(tmp_path):
    bad = {'turn': 'discover', 'part': {}, 'discover': None}
    backend = anthropic_backend([anthropic_reply([tool_block(bad)])], structured_output_retries=0)
    with pytest.raises(InferenceError, match="'received'"):
        backend.infer('p', ENVELOPE, tmp_path / 'c1')


def test_unexpected_fields_are_named_too(tmp_path):
    bad = {'turn': 'd', 'part': None, 'discover': None, 'surprise': 1}
    backend = anthropic_backend([anthropic_reply([tool_block(bad)])], structured_output_retries=0)
    with pytest.raises(InferenceError, match="'surprise'"):
        backend.infer('p', ENVELOPE, tmp_path / 'c1')


def test_usage_is_recorded_even_when_the_call_fails(tmp_path):
    usage = SimpleNamespace(input_tokens=30, output_tokens=9,
                            cache_read_input_tokens=0, cache_creation_input_tokens=0)
    backend = anthropic_backend([anthropic_reply([tool_block({'nope': 1})], usage=usage)],
                                structured_output_retries=0)
    with pytest.raises(InferenceError):
        backend.infer('p', SCHEMA, tmp_path / 'c1')
    assert backend.calls[0]['usage']['input_tokens'] == 30
    assert backend.budget.llm_input_tokens == 30
