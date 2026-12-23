"""Transfer frozen Java-derived REACCEPT principles to C/C++ fuzz-harness terms.

This reads only the two training-derived CSVs. It never opens the 48 evaluation
cases, their labels, or prior predictions.
"""

import csv
import hashlib
import json
import os
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "experiences/java"
OUTPUT = HERE / "transferred_experiences"
MODEL = "deepseek/deepseek-v4.1-flash"
SYSTEM_PROMPT = """You are adapting general software test maintenance principles from Java unit tests to C/C++ fuzz harnesses.
Rewrite only the supplied experience text. Preserve every distinct conditional rule and its positive or negative decision polarity. Preserve ordering where possible. Use C/C++ terms: production methods become library functions or APIs; tests become fuzz harnesses; parameter and return changes become call signatures, values, and status/error handling. Translate Java-only exception or annotation concepts only when there is a meaningful C/C++ equivalent; otherwise state the general contract condition without inventing an equivalence. Consider C/C++ concerns such as input construction, ownership, build/link compatibility, state, and lifecycle only when the source rule logically supports them. Do not add new principles, case facts, examples, scores, or claims about any evaluation dataset. Do not use labels or prior predictions. Keep the rewritten text no longer than the source text. Output only the rewritten principle text in English."""


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    prompt_file = OUTPUT / "transfer_prompt.txt"
    if not prompt_file.exists():
        prompt_file.write_text(SYSTEM_PROMPT + "\n", encoding="utf-8")
    elif prompt_file.read_text(encoding="utf-8").strip() != SYSTEM_PROMPT:
        raise RuntimeError("Transfer prompt changed after the run started")
    trace_path = OUTPUT / "trace.jsonl"
    trace = {}
    if trace_path.exists():
        for line in trace_path.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            trace[(item["polarity"], item["index"])] = item

    llm = ChatOpenAI(model=MODEL, temperature=0, max_tokens=12000, request_timeout=300)
    for polarity, name in (("positive", "final_positive_experiences.csv"),
                           ("negative", "final_negative_experiences.csv")):
        rows = read_rows(SOURCE / name)
        for index, row in enumerate(rows):
            key = (polarity, index)
            source = row["Final Experience"]
            if key in trace:
                if trace[key]["source_sha256"] != sha256(source):
                    raise RuntimeError(f"Source experience changed: {key}")
                continue
            print(f"Transferring {polarity} {index + 1}/{len(rows)}", flush=True)
            if "no experience found" in source.lower() and len(source) < 500:
                transferred = "No transferable principle was present in the source experience."
                finish_reason = "source_placeholder"
            else:
                messages = [SystemMessage(content=SYSTEM_PROMPT),
                            HumanMessage(content=f"Source polarity: {polarity}\n\nSource experience:\n{source}")]
                answer = llm.invoke(messages)
                finish_reason = answer.response_metadata.get("finish_reason")
                if finish_reason != "stop" or not isinstance(answer.content, str) or not answer.content.strip():
                    raise RuntimeError(f"Incomplete transfer {key}: finish_reason={finish_reason!r}")
                transferred = answer.content.strip()
            item = {"polarity": polarity, "index": index,
                    "source_sha256": sha256(source), "transferred": transferred,
                    "finish_reason": finish_reason, "model": MODEL}
            with trace_path.open("a", encoding="utf-8") as file:
                file.write(json.dumps(item, ensure_ascii=False) + "\n")
            trace[key] = item
        output_path = OUTPUT / name
        with output_path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=["Label Type", "Final Experience"])
            writer.writeheader()
            for index, row in enumerate(rows):
                writer.writerow({"Label Type": row["Label Type"],
                                 "Final Experience": trace[(polarity, index)]["transferred"]})
        print(f"Saved {output_path} ({len(rows)} rows)", flush=True)


if __name__ == "__main__":
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY placeholder must be set for the local API client")
    main()
