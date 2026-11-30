"""Replaceable model backends driven directly through provider SDKs (API keys).

Every backend exposes the same call as v8 did:

    client.infer(prompt, schema, output, session=None, fork=False, persist=False)

* session=None starts a fresh conversation; persist=True keeps it resumable.
* session=<id> continues that conversation; only the new prompt is sent, the
  earlier turns are replayed from this process's transcript.
* fork=True (with session) branches a new conversation from that context, so a
  reviewer can see the evidence without sharing later turns.

After each call, client.last_session holds the conversation id. Each call is
recorded in client.calls with usage normalized to input/cached/cache-write/
output tokens.

What changed from v8
--------------------
v8 spawned the Codex / Claude Code CLIs as subprocesses and let them own the
conversation; a "session" was the CLI's own thread id. v9 talks to the HTTP API
through the provider SDK and owns the conversation itself: a "session" is a key
into `self.transcripts`, and resuming replays the stored messages. Prompts,
schemas, the cascade, and the budget accounting are unchanged.

The answer is still structured output, now obtained by forcing one tool call
(or a strict json_schema response format on the OpenAI side). No agent tools are
offered, so the model cannot read files or run commands: the evidence is the
prompt, exactly as before.
"""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from pathlib import Path

from scheme_v9.llm.schema import validate_schema
from scheme_v9.util import digest, write_json


class InferenceError(RuntimeError):
    pass


class TransientFailure(InferenceError):
    """Network, overload or rate-limit failure; the same call may be retried."""


class ContentFlagged(InferenceError):
    """The provider's safety filter refused the request; not retried."""


class QuotaExhausted(InferenceError):
    """Account usage limit reached; the batch must stop, not record unknown."""


TRANSIENT_MARKERS = ('at capacity', '429', 'too many requests', 'overloaded', 'connection failed',
                     'error sending request', 'tls handshake', 'stream disconnected', 'timed out',
                     'connection reset', 'econnreset', 'socket hang up', '529', '503', '502',
                     'request timeout', 'server error', 'bad gateway', 'service unavailable',
                     'temporarily unavailable', 'try again')
QUOTA_MARKERS = ('usage limit', "you've hit your", 'you’ve hit your', 'purchase more credits',
                 'credit balance is too low', 'quota exceeded', 'limit reached', 'insufficient_quota',
                 'insufficient balance', 'billing')


FLAG_MARKERS = ('flagged for possible cybersecurity risk', 'content_policy_violation', 'policy violation',
                'violates our usage policy', 'usage policy', 'content_filter', 'responsible ai')

# HTTP statuses worth another attempt; everything else is a semantic failure.
TRANSIENT_STATUS = (408, 409, 425, 429, 500, 502, 503, 504, 520, 522, 524, 529)

TOOL_NAME = 'structured_output'
TOOL_DESCRIPTION = ('Return the answer for this turn. Call this tool exactly once, with arguments that '
                    'satisfy the schema. Do not answer in plain text and do not call it more than once.')
RETRY_NOTE = ('Your previous output could not be used: {problem}\n'
              'Send the same answer again as a single valid {how}. Change only the formatting, not the content.')

SYSTEM = ('You are a static code reviewer for software maintenance: you decide whether a fuzz-testing '
          'harness must be updated after a library change. All evidence is in the user messages. '
          'Answer only with the requested structured output.')


def classify_failure(text):
    lowered = text.lower()
    if any(m in lowered for m in QUOTA_MARKERS):
        return QuotaExhausted
    if any(m in lowered for m in FLAG_MARKERS):
        return ContentFlagged
    if any(m in lowered for m in TRANSIENT_MARKERS):
        return TransientFailure
    return InferenceError


def walk(value, schema, path):
    """Follow a validator path like `$.discover.scope` into a value and schema."""
    token, index = ('', 0)
    for part in path[1:].replace('[', '.[').split('.'):
        if not part:
            continue
        if 'anyOf' in schema:
            schema = next((o for o in schema['anyOf'] if o.get('type') == 'object'), schema['anyOf'][0])
        if part.startswith('['):
            index = int(part[1:-1])
            value, schema = (value[index], schema['items'])
        else:
            token = part
            value, schema = (value[token], schema['properties'][token])
    if 'anyOf' in schema:
        schema = next((o for o in schema['anyOf'] if o.get('type') == 'object'), schema['anyOf'][0])
    return value, schema


def field_hint(data, schema, message):
    """Turn "$.x: missing or extra fields" into the names that are wrong.

    A model that keeps re-sending the same shape needs to be told which fields,
    not that some field is off; the CLIs of v8 named them and so does this.
    """
    if 'missing or extra fields' not in message:
        return message
    path = message.split(':', 1)[0]
    try:
        value, sub = walk(data, schema, path)
        missing = sorted(set(sub['properties']) - set(value))
        extra = sorted(set(value) - set(sub['properties']))
    except (KeyError, IndexError, TypeError, ValueError):
        return message
    parts = []
    if missing:
        parts.append('it is missing the required field(s) ' + ', '.join(repr(m) for m in missing)
                     + ' (send them explicitly, using null where a section does not apply)')
    if extra:
        parts.append('it has the unexpected field(s) ' + ', '.join(repr(e) for e in extra))
    return (f'at {path}, ' + '; and '.join(parts)) if parts else message


def classify_exception(exc):
    """Map an SDK exception to one of the failure classes above."""
    name = type(exc).__name__
    if 'Timeout' in name or 'Connection' in name or 'APIConnection' in name:
        return TransientFailure
    status = getattr(exc, 'status_code', None) or getattr(getattr(exc, 'response', None), 'status_code', None)
    if isinstance(status, int):
        if status in TRANSIENT_STATUS and classify_failure(str(exc)) is not QuotaExhausted:
            return TransientFailure
        if status in (401, 403):
            return InferenceError
    return classify_failure(str(exc))


AGENT_NUDGE = ('Now give the final answer for the request above, as the required '
                'structured output. Do not repeat the analysis.')


class APIBackend:
    """Shared orchestration: conversations, records, budget, schema checking.

    Subclasses provide `sdk_client`, `complete`, `extract` and `usage`.
    """

    provider = 'api'
    supports_fork = True
    key_env = ()
    base_url_env = ()

    def __init__(self, config, budget):
        self.config, self.budget = (config, budget)
        self.calls = []
        self.last_session = None
        # A session is a conversation this process owns: id -> list of messages.
        self.transcripts = {}
        # CLI 仿真：配置里没有 cli_emulation 时为空 dict，所有相关分支都不走，
        # 行为与未加该功能前逐字节一致。
        self.emu = self.load_emulation()
        self.client = self.sdk_client()

    # -- CLI emulation -----------------------------------------------------
    def load_emulation(self):
        """Resolve the cli_emulation block; `envelope` points at a JSON file
        holding the exact strings captured from the CLI's real request."""
        spec = self.config.get('cli_emulation')
        if not spec:
            return {}
        data = dict(spec)
        path = data.pop('envelope', None)
        if path:
            data.update(json.loads(Path(path).read_text(encoding='utf-8')))
        return data

    def decorate(self, messages):
        """Prepend the CLI's <system-reminder> to the first user message."""
        prefix = self.emu.get('user_prefix')
        if not prefix:
            return list(messages)
        out, done = [], False
        for m in messages:
            if m.get('role') == 'user' and not done:
                out.append({**m, 'content': prefix + m['content']})
                done = True
            else:
                out.append(m)
        return out

    # -- credentials -----------------------------------------------------
    def credentials(self):
        names = (self.config['api_key_env'],) if self.config.get('api_key_env') else self.key_env
        key = next((os.environ[n] for n in names if os.environ.get(n)), None)
        if not key:
            raise InferenceError(f'{self.provider}: no API key in ' + ' / '.join(names))
        base = self.config.get('base_url') or next(
            (os.environ[n] for n in self.base_url_env if os.environ.get(n)), None)
        return key, base

    def sdk_client(self):
        raise NotImplementedError

    def close(self):
        self.transcripts.clear()
        closer = getattr(self.client, 'close', None)
        if closer:
            try:
                closer()
            except Exception:  # a closed transport must never fail a run
                pass

    # -- per-provider request ---------------------------------------------
    def system_prompt(self):
        return self.config.get('system_prompt', SYSTEM)

    def complete(self, messages, schema, timeout, free=False):
        """Send one request and return the raw SDK response object.

        `free=True` drops the structured-output constraint, which is how the
        CLI's own agent turns ran before it finally called StructuredOutput.
        """
        raise NotImplementedError

    def extract(self, response, schema):
        """Return (data or None, assistant text for the transcript, problem)."""
        raise NotImplementedError

    def usage(self, response):
        """Return usage normalized to the shared counter names, or None."""
        raise NotImplementedError

    def event(self, response):
        """A JSON-serializable record of one response, for events.jsonl."""
        dump = getattr(response, 'model_dump', None)
        try:
            return dump(mode='json') if dump else json.loads(json.dumps(response, default=str))
        except Exception:
            return {'repr': str(response)[:20000]}

    def per_turn(self, usage, session):
        """Usage of this turn only; both SDKs already report per request."""
        return usage

    # -- shared helpers ----------------------------------------------------
    @staticmethod
    def add(left, right):
        if left is None:
            return right
        if right is None:
            return left
        merged = {k: (left.get(k) or 0) + (right.get(k) or 0)
                  for k in ('input_tokens', 'cached_input_tokens', 'cache_write_input_tokens', 'output_tokens')}
        reasoning = [u.get('reasoning_output_tokens') for u in (left, right) if u.get('reasoning_output_tokens')]
        merged['reasoning_output_tokens'] = sum(reasoning) if reasoning else None
        merged['raw'] = [left.get('raw'), right.get('raw')]
        return merged

    def ask(self, messages, schema, timeout, events, record):
        """One logical call: request, then re-ask while the output is unusable.

        The CLIs of v8 retried structured output internally; this is the same
        guarantee, kept here so a model that formats badly does not cost the
        caller a semantic `unknown` on the first slip. Usage accumulates into
        `record` as it goes, so a call that ends in failure still reports it.
        """
        attempts = max(0, int(self.config.get('structured_output_retries', 2)))
        conversation, problem = (list(messages), '')
        for _ in range(int(self.emu.get('agent_turns', 0))):
            # The CLI reported num_turns: 3 for one logical turn: the model saw
            # its own intermediate output as history before answering. Reproduce
            # that, so the context the model reads matches the CLI's.
            try:
                response = self.complete(conversation, schema, timeout, free=True)
            except Exception as exc:
                raise classify_exception(exc)(f'{self.provider} request failed: {str(exc)[:300]}') from exc
            events.append(self.event(response))
            record['usage'] = self.add(record['usage'], self.usage(response))
            _, text, _ = self.extract(response, schema)
            conversation = conversation + [
                self.assistant_message(text or '(no output)'),
                self.user_message(self.emu.get('agent_nudge') or AGENT_NUDGE)]
            record['cli_emulation_turns'] = record.get('cli_emulation_turns', 0) + 1
        for attempt in range(attempts + 1):
            try:
                response = self.complete(conversation, schema, timeout)
            except Exception as exc:
                raise classify_exception(exc)(f'{self.provider} request failed: {str(exc)[:300]}') from exc
            events.append(self.event(response))
            record['usage'] = self.add(record['usage'], self.usage(response))
            data, text, problem = self.extract(response, schema)
            if data is not None:
                try:
                    validate_schema(data, schema)
                except ValueError as exc:
                    data, problem = (None, 'the arguments did not match the schema: '
                                     + field_hint(data if data is not None else {}, schema, str(exc)))
            if data is not None:
                record['structured_output_retries_used'] = attempt
                return data
            if attempt >= attempts:
                break
            conversation = conversation + [
                self.assistant_message(text or '(no usable output)'),
                self.user_message(RETRY_NOTE.format(problem=problem, how=self.output_shape()))]
        raise InferenceError(f'structured_output_unusable after {attempts + 1} attempts: {problem[:300]}')

    def account(self, record, sid, reserved, strict):
        """Record this turn's usage and reconcile it against the reservation."""
        usage = record['usage'] = self.per_turn(record['usage'], sid)
        if not (usage and isinstance(usage.get('input_tokens'), int)):
            return
        total = usage['input_tokens'] + (usage.get('cached_input_tokens') or 0) + (usage.get('cache_write_input_tokens') or 0)
        self.budget.llm_input_tokens += total - reserved
        if strict and self.budget.llm_input_tokens > self.budget.limits.max_llm_input_tokens:
            self.budget.fail('llm_actual_input_tokens_exhausted')

    def output_shape(self):
        return f'call of the {TOOL_NAME} tool'

    def user_message(self, text):
        return {'role': 'user', 'content': text}

    def assistant_message(self, text):
        return {'role': 'assistant', 'content': text}

    # -- the call ----------------------------------------------------------
    def infer(self, prompt, schema, output: Path, session=None, fork=False, persist=False):
        reserved = (len(prompt.encode()) + len(json.dumps(schema))) // 3 + 12000
        self.budget.charge_llm(reserved)
        output.mkdir(parents=True, exist_ok=False)
        (output / 'prompt.txt').write_text(prompt, encoding='utf-8')
        write_json(output / 'schema.json', schema)
        started = time.monotonic()
        record = {'provider': self.provider, 'prompt_hash': digest(prompt.encode()), 'reserved_input_tokens': reserved,
                  'model': self.config['model'], 'reasoning_effort': self.config.get('reasoning_effort', 'medium'),
                  'session_in': session, 'fork': fork, 'session_out': None, 'compacted': False,
                  'tools_used': [], 'usage': None, 'error': None}
        self.calls.append(record)
        events = []
        try:
            if session is not None and session not in self.transcripts:
                raise InferenceError(f'unknown session: {session}')
            history = list(self.transcripts.get(session, ())) if session else []
            sid = session if (session and not fork) else uuid.uuid4().hex
            record['turns_replayed'] = len(history) // 2
            remaining = self.budget.limits.seconds - (self.budget.clock() - self.budget.started)
            timeout = min(self.config.get('timeout_seconds', 300), max(1, remaining))
            record['timeout_seconds'] = timeout
            messages = history + [self.user_message(prompt)]
            try:
                data = self.ask(messages, schema, timeout, events, record)
            except Exception:
                # v8 recorded usage and charged the budget even when the call
                # ended in an error; a failed turn still costs tokens.
                self.account(record, sid, reserved, strict=False)
                raise
            self.account(record, sid, reserved, strict=True)
            record['session_out'] = sid
            # The assistant turn is stored as the JSON it produced, so a resumed
            # conversation is plain alternating text and its prefix stays
            # byte-identical across turns (which is what prompt caching needs).
            if persist or session:
                self.transcripts[sid] = messages + [self.assistant_message(json.dumps(data, ensure_ascii=False))]
            self.last_session = sid
            if record['tools_used']:
                raise InferenceError('Inference attempted prohibited tools: ' + repr(record['tools_used']))
            write_json(output / 'response.json', data)
            validate_schema(data, schema)
            return data
        except (ValueError, OSError, RuntimeError) as exc:
            record['error'] = str(exc)
            record['error_type'] = type(exc).__name__
            raise
        finally:
            # `runner.retry_reason` scans events.jsonl for policy refusals.
            with (output / 'events.jsonl').open('w', encoding='utf-8') as handle:
                for item in events:
                    handle.write(json.dumps(item, ensure_ascii=False, default=str) + '\n')
            record['seconds'] = round(time.monotonic() - started, 3)
            write_json(output / 'call.json', record)


class AnthropicAPI(APIBackend):
    """Anthropic Messages API: one forced tool call carries the answer."""

    provider = 'anthropic_api'
    key_env = ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN')
    base_url_env = ('ANTHROPIC_BASE_URL',)

    def sdk_client(self):
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover - dependency is declared
            raise InferenceError('anthropic SDK not installed') from exc
        key, base = self.credentials()
        options = {'api_key': key, 'max_retries': 0}
        if base:
            options['base_url'] = base
        return anthropic.Anthropic(**options)

    def cached(self, messages):
        """Mark the end of this turn's prefix so the next turn can reuse it."""
        if not self.config.get('prompt_cache', True) or not messages:
            return messages
        marked = list(messages)
        last = dict(marked[-1])
        content = last['content']
        blocks = [{'type': 'text', 'text': content}] if isinstance(content, str) else [dict(b) for b in content]
        blocks[-1] = {**blocks[-1], 'cache_control': {'type': 'ephemeral'}}
        last['content'] = blocks
        marked[-1] = last
        return marked

    def complete(self, messages, schema, timeout, free=False):
        # `free` is accepted for interface parity; CLI emulation is only wired
        # for the OpenAI path, which is what every v9 run used.
        system = self.system_prompt()
        options = {'model': self.config['model'],
                   'max_tokens': int(self.config.get('max_output_tokens', 32000)),
                   'messages': self.cached(self.decorate(messages)),
                   'tools': [{'name': TOOL_NAME, 'description': TOOL_DESCRIPTION, 'input_schema': schema}],
                   'timeout': timeout}
        if system:
            options['system'] = system
        thinking = self.config.get('thinking_budget_tokens')
        if thinking:
            # Extended thinking forbids a forced tool choice, so ask for it instead.
            options['thinking'] = {'type': 'enabled', 'budget_tokens': int(thinking)}
            options['tool_choice'] = {'type': 'auto'}
        else:
            options['tool_choice'] = {'type': 'tool', 'name': TOOL_NAME}
        return self.client.messages.create(**options)

    def extract(self, response, schema):
        texts, data = ([], None)
        for block in getattr(response, 'content', []) or []:
            kind = getattr(block, 'type', None)
            if kind == 'tool_use' and getattr(block, 'name', None) == TOOL_NAME and data is None:
                data = getattr(block, 'input', None)
            elif kind == 'text':
                texts.append(getattr(block, 'text', ''))
        text = '\n'.join(t for t in texts if t)
        if data is None:
            stop = getattr(response, 'stop_reason', None)
            if stop == 'max_tokens':
                return None, text, 'the answer was cut off by max_tokens before the tool call completed'
            return None, text, f'no {TOOL_NAME} tool call was made (stop_reason={stop})'
        if not isinstance(data, dict):
            return None, text, 'the tool arguments were not a JSON object'
        return data, text, ''

    def usage(self, response):
        raw = getattr(response, 'usage', None)
        if not raw:
            return None
        get = (lambda name: getattr(raw, name, 0) or 0)
        return {'input_tokens': get('input_tokens'),
                'cached_input_tokens': get('cache_read_input_tokens'),
                'cache_write_input_tokens': get('cache_creation_input_tokens'),
                'output_tokens': get('output_tokens'), 'reasoning_output_tokens': None,
                'raw': self.event(raw)}


class OpenAIAPI(APIBackend):
    """OpenAI Chat Completions: a strict json_schema response, or a forced tool."""

    provider = 'openai_api'
    key_env = ('OPENAI_API_KEY',)
    base_url_env = ('OPENAI_BASE_URL',)

    def __init__(self, config, budget):
        super().__init__(config, budget)
        # 'json_schema' is stricter where the server implements it; 'tool' works
        # on any Chat Completions endpoint. A server that rejects the response
        # format once makes this fall back for the rest of the run.
        self.mode = config.get('structured_output_mode', 'json_schema')

    def sdk_client(self):
        try:
            import openai
        except ImportError as exc:  # pragma: no cover - dependency is declared
            raise InferenceError('openai SDK not installed') from exc
        key, base = self.credentials()
        options = {'api_key': key, 'max_retries': 0}
        if base:
            options['base_url'] = base
        return openai.OpenAI(**options)

    def system_prompt(self):
        # v8 sent no system prompt through the Codex CLI; keep that default.
        return self.config.get('system_prompt')

    def output_shape(self):
        return 'JSON object' if self.mode == 'json_schema' else f'call of the {TOOL_NAME} function'

    def request(self, messages, schema, timeout, free=False):
        system = self.system_prompt()
        payload = [{'role': 'system', 'content': b}
                   for b in self.emu.get('system_blocks_before_ours', ())]
        payload += [{'role': 'system', 'content': system}] if system else []
        payload += self.decorate(messages)
        env = self.emu.get('env_system_message')
        if env:
            # The CLI put this one AFTER the user message; keep that order.
            payload = payload + [{'role': 'system', 'content': env}]
        options = {'model': self.config['model'], 'messages': payload, 'timeout': timeout}
        if self.config.get('max_output_tokens'):
            options['max_completion_tokens'] = int(self.config['max_output_tokens'])
        effort = self.config.get('reasoning_effort')
        if effort and effort != 'none':
            options['reasoning_effort'] = effort
        if free:
            return options
        if self.mode == 'json_schema':
            options['response_format'] = {'type': 'json_schema', 'json_schema': {
                'name': TOOL_NAME, 'strict': True, 'schema': schema}}
        else:
            options['tools'] = [{'type': 'function', 'function': {
                'name': TOOL_NAME, 'description': TOOL_DESCRIPTION, 'parameters': schema}}]
            options['tool_choice'] = 'auto' if self.mode == 'tool_auto' else {'type': 'function', 'function': {'name': TOOL_NAME}}
        return options

    def complete(self, messages, schema, timeout, free=False):
        try:
            return self.client.chat.completions.create(**self.request(messages, schema, timeout, free))
        except Exception as exc:
            unsupported = 'response_format' in str(exc) or 'json_schema' in str(exc)
            if self.mode == 'json_schema' and unsupported and classify_exception(exc) is InferenceError:
                self.mode = 'tool'
                return self.client.chat.completions.create(**self.request(messages, schema, timeout, free))
            raise

    def extract(self, response, schema):
        choices = getattr(response, 'choices', None) or []
        if not choices:
            return None, '', 'the response carried no choices'
        choice = choices[0]
        message = getattr(choice, 'message', None)
        text = (getattr(message, 'content', None) or '') if message else ''
        for call in (getattr(message, 'tool_calls', None) or []):
            function = getattr(call, 'function', None)
            if function is not None and getattr(function, 'name', None) == TOOL_NAME:
                try:
                    return json.loads(function.arguments), text, ''
                except (json.JSONDecodeError, TypeError) as exc:
                    return None, function.arguments or text, f'the function arguments were not valid JSON ({exc})'
        if getattr(choice, 'finish_reason', None) == 'length':
            return None, text, 'the answer was cut off by the output token limit'
        if not text.strip():
            return None, text, f'no {TOOL_NAME} output was produced (finish_reason={getattr(choice, "finish_reason", None)})'
        try:
            return json.loads(text), text, ''
        except json.JSONDecodeError as exc:
            if self.mode == 'tool_auto':
                fenced = re.search(r'```(?:json)?\s*(.*?)\s*```', text, re.DOTALL)
                candidate = fenced.group(1).strip() if fenced else text.strip()
                i, j = candidate.find('{'), candidate.rfind('}')
                if i != -1 and j > i:
                    try:
                        return json.loads(candidate[i:j + 1]), text, ''
                    except json.JSONDecodeError:
                        pass
            return None, text, f'the reply was not valid JSON ({exc})'

    def usage(self, response):
        raw = getattr(response, 'usage', None)
        if not raw:
            return None
        prompt = getattr(raw, 'prompt_tokens', 0) or 0
        cached = getattr(getattr(raw, 'prompt_tokens_details', None), 'cached_tokens', 0) or 0
        reasoning = getattr(getattr(raw, 'completion_tokens_details', None), 'reasoning_tokens', None)
        return {'input_tokens': prompt - cached, 'cached_input_tokens': cached,
                'cache_write_input_tokens': 0, 'output_tokens': getattr(raw, 'completion_tokens', 0) or 0,
                'reasoning_output_tokens': reasoning, 'raw': self.event(raw)}


class Retrying:
    """Retry only transient failures; quota and semantic failures propagate."""

    def __init__(self, backend):
        self.backend = backend

    def __getattr__(self, name):
        return getattr(self.backend, name)

    def infer(self, prompt, schema, output, session=None, fork=False, persist=False):
        retries = self.backend.config.get('transient_retries', 3)
        for attempt in range(retries + 1):
            location = output if attempt == 0 else output.with_name(output.name + f'_retry_{attempt}')
            try:
                return self.backend.infer(prompt, schema, location, session=session, fork=fork, persist=persist)
            except TransientFailure:
                if attempt >= retries:
                    raise
                self.backend.budget.check()
                time.sleep(min(30, 5 * 2 ** attempt))


BACKENDS = {'anthropic_api': AnthropicAPI, 'openai_api': OpenAIAPI}


def make_client(llm_config, budget):
    provider = llm_config.get('provider', 'anthropic_api')
    if provider not in BACKENDS:
        raise ValueError('unknown llm provider: ' + provider)
    return Retrying(BACKENDS[provider](llm_config, budget))
