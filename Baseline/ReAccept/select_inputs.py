"""Select relevant changed production hunks within the 32K local model budget.

Selection uses only input/change.diff and input/harness, never labels or
verification files. Every omission is recorded in the output audit.
"""

import json
import re
from pathlib import Path

import tiktoken


ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "preprocessed"
OUTPUT = ROOT / "rebuilt_inputs"
MAX_PROMPT_ESTIMATE = 25000
PROMPT_OVERHEAD_ESTIMATE = 500
MAX_HUNK_PAIR_TOKENS = 1600
WORD_RE = re.compile(r"[A-Za-z_][A-Za-z_0-9]{3,}")
STOPWORDS = {"const", "void", "char", "size", "return", "static", "unsigned", "include",
             "struct", "class", "public", "private", "int", "long", "true", "false",
             "null", "data", "input", "file", "length", "buffer", "test", "fuzz"}


def token_count(encoding, text: str) -> int:
    return len(encoding.encode(text))


def clip(encoding, text: str, limit: int) -> tuple[str, bool]:
    tokens = encoding.encode(text)
    if len(tokens) <= limit:
        return text, False
    head = limit // 2
    tail = limit - head - 25
    clipped = (encoding.decode(tokens[:head]) + "\n[... source excerpt omitted for context budget ...]\n"
               + encoding.decode(tokens[-tail:]))
    return clipped, True


def main() -> None:
    encoding = tiktoken.get_encoding('cl100k_base')
    experience_tokens = 15975  # frozen selection budget from the 48-case run

    OUTPUT.mkdir(parents=True, exist_ok=True)
    summary = []

    for path in sorted(INPUT.glob("V3-*.json")):
        case = json.loads(path.read_text(encoding="utf-8"))
        harness = case["old_test"]
        harness_tokens = token_count(encoding, harness)
        source_budget = MAX_PROMPT_ESTIMATE - experience_tokens - PROMPT_OVERHEAD_ESTIMATE - harness_tokens
        if source_budget < 1000:
            raise RuntimeError(f"Insufficient source budget for {case['case_id']}: {source_budget}")
        identifiers = {w.lower() for w in WORD_RE.findall(harness)
                       if w.lower() not in STOPWORDS}
        ranked = []
        for index, hunk in enumerate(case["production_hunks_data"]):
            changed_words = {w.lower() for w in WORD_RE.findall(hunk["old"] + hunk["new"])}
            overlap = identifiers & changed_words
            score = sum(min(len(word), 25) for word in overlap)
            if Path(hunk["path"]).suffix.lower() in {".h", ".hpp"}:
                score += 5
            ranked.append((-score, index, hunk))
        ranked.sort()

        selected = []
        old_parts = []
        new_parts = []
        used = 0
        for neg_score, index, hunk in ranked:
            remain = source_budget - used
            if remain < 120:
                break
            header = f"// Changed production excerpt: {hunk['path']} {hunk['header']}\n"
            side_limit = min(MAX_HUNK_PAIR_TOKENS // 2, max(40, (remain - 40) // 2))
            old, old_clipped = clip(encoding, hunk["old"], side_limit)
            new, new_clipped = clip(encoding, hunk["new"], side_limit)
            old_part = header + old
            new_part = header + new
            cost = token_count(encoding, old_part) + token_count(encoding, new_part)
            if cost > remain:
                continue
            old_parts.append(old_part)
            new_parts.append(new_part)
            used += cost
            selected.append({"hunk_index": index, "path": hunk["path"],
                             "relevance_score": -neg_score,
                             "old_clipped": old_clipped, "new_clipped": new_clipped})

        if not selected:
            raise RuntimeError(f"No changed production excerpts selected for {case['case_id']}")
        output = {
            "case_id": case["case_id"], "project": case["project"],
            "old_product": "\n\n".join(old_parts),
            "new_product": "\n\n".join(new_parts),
            "old_test": harness,
            "audit": {
                "source_diff_sha256": case["audit"]["source_diff_sha256"],
                "experience_tokens_est": experience_tokens,
                "harness_tokens_est": harness_tokens,
                "source_tokens_est": used,
                "total_prompt_tokens_est": experience_tokens + PROMPT_OVERHEAD_ESTIMATE + harness_tokens + used,
                "total_production_hunks": len(ranked),
                "selected_hunks": selected,
                "omitted_hunk_indices": sorted(set(range(len(ranked))) - {x["hunk_index"] for x in selected}),
                "selection_method": "identifier overlap with harness, then original order; clipped head/tail for oversized hunks",
            },
        }
        (OUTPUT / path.name).write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
        summary.append({"case_id": case["case_id"], **output["audit"]})

    (OUTPUT / "selection_audit.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Selected {len(summary)} cases; max prompt estimate "
          f"{max(x['total_prompt_tokens_est'] for x in summary)}; "
          f"clipped cases {sum(any(h['old_clipped'] or h['new_clipped'] for h in x['selected_hunks']) for x in summary)}")


if __name__ == "__main__":
    main()
