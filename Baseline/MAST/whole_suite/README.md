# MAST-C-wholesuite

C/C++ adaptation of **MAST** (*Multi-agent Multi-source Test Maintenance*)
for fuzz harnesses, with a **whole-suite** candidate pool.

For each dataset sample (one real library-change commit + the fuzz harness of
that library) the pipeline runs the same three retrieval routes as MAST —
semantic RAG, lexical BM25, static call graph — fuses them, checks the
candidates, and outputs which harness function(s) need maintenance.

This repository is based on the upstream MAST implementation
(<https://github.com/Roy19921010/MAST>, MPL-2.0, © Jingxiong Liu) and adds:

- **C/C++ language layer**: tree-sitter based function-level call graph,
  libFuzzer / GoogleTest / Catch2 test-unit discovery, C/C++ prompts
  (`prompts_c/`), and identity-aware post-check.
- **Whole-suite candidate pool**: every visible test/harness file in the
  sample is a candidate (all fuzz targets in `input/harness/` plus the
  project's own test tree in `input/source/`), not just the single harness
  named by the sample.
- **Harness-qualified unit ids**: a unit is `relative/path#function`
  (e.g. `harness/oss-fuzz/checksum_fuzzer#LLVMFuzzerTestOneInput`), so
  multiple `LLVMFuzzerTestOneInput` definitions stay distinct.
- **No truncation by default** (`--max-tests 0 --max-rows 0`), one hunk per
  row as in the Java pipeline.
- **Target-harness-hit metrics**: a stage predicts a sample positive iff its
  output list hits a function of the sample's *own* harness file; hits on
  other harnesses never count.

See [`docs/wholesuite_fix_2026-12-13.md`](docs/wholesuite_fix_2026-12-13.md)
for the detailed change list and verification notes (in Chinese).

## Dataset layout

The Harness-Degradation Dataset (v9) is not included in this repository.
Pass its path with `--dataset` (default: `../Dataset-v9/Dataset-v7/dataset`).

```
<dataset>/
  cases/.../<V3-xx_...>/
    input/source/      post-change library tree (M)
    input/harness/     fuzz harness file(s) + build script
    input/change.diff  M^1 -> M library change
    case.json          id, project, harness_target, harness_files, ...
    label.json         label (positive/negative), need_visibility, degradation_type
    meta.json
```

48 samples: 24 positive / 24 negative; visibility explicit/silent; six
degradation types (`api`, `configuration`, `input_format`, `state`,
`lifecycle`, `mix`).

## Install

Python 3.10.

```bash
pip install -e .
```

Dependencies are pinned in `pyproject.toml` (langchain / langgraph / openai /
faiss-cpu / rank_bm25 / tree_sitter_languages / ...).

## Configuration

The code is configured through environment variables (no keys are stored in
the repo):

| variable | meaning |
|---|---|
| `API_KEY` | chat endpoint key |
| `API_BASE_URL` | OpenAI-compatible chat base URL (`.../v1`) |
| `MAST_LLM_MODEL` | chat model name |
| `MAST_LLM_MODE` | `openai` or `mock` (fully offline) |
| `MAST_LLM_MAX_TOKENS` / `MAST_LLM_TIMEOUT` / `MAST_LLM_MAX_RETRIES` | chat request knobs |
| `EMBEDDING_API_KEY` / `EMBEDDING_BASE_URL` / `EMBEDDING_MODEL` | embedding endpoint (falls back to the chat key/URL) |
| `EMBEDDING_BATCH_SIZE` | embedding batch size |
| `MAST_EMBEDDING_MODE` | `openai` or `hashing` (offline) |
| `MAST_LANG` | `c` for the C/C++ layer (set by `run_dataset_v9.py`) |
| `MAST_C_MAX_TESTS` | cap on candidate units (0 = whole suite, default) |
| `MAST_C_TEST_FILES` / `MAST_C_TEST_DIRS` / `MAST_C_PROD_FILES` | per-case corpus manifest (set by `run_dataset_v9.py`) |
| `MAST_WORK_KEY` | key for call-graph / BM25 / summary artifacts |
| `MAST_BM25_TOP_K` / `MAST_BM25_MIN_SCORE` / `MAST_RAG_TOP_K` / `MAST_RAG_THRESHOLD` | retrieval knobs |
| `MAST_BM25_VARIANT` | `okapi` (default) or `plus` |
| `MAST_CC_SUMMARY_IDENTITY` | `1` (default) prepends `Test name: <unit_id>` to C summaries |

## Quick start

Offline check — candidate pool only, no LLM / embedding calls:

```bash
python verify_wholesuite.py --dataset /path/to/Dataset-v9/Dataset-v7/dataset --limit 8
```

Fully offline smoke run (mock LLM, hashing embeddings):

```bash
MAST_LLM_MODE=mock MAST_EMBEDDING_MODE=hashing \
python run_dataset_v9.py --dataset /path/to/dataset --only V3-23 \
  --max-tests 0 --max-rows 0 --out dataset_results/smoke
```

Real run + three-stage evaluation:

```bash
export API_KEY=...  API_BASE_URL=...  MAST_LLM_MODEL=...
export EMBEDDING_API_KEY=...  EMBEDDING_BASE_URL=...  EMBEDDING_MODEL=text-embedding-v3

python -u run_dataset_v9.py --dataset /path/to/dataset \
  --out dataset_results/v9_wholesuite \
  --max-tests 0 --max-rows 0 --resume

python eval_three_stages.py --out dataset_results/v9_wholesuite
```

Or use the example wrapper:

```bash
API_KEY=... API_BASE_URL=... MAST_LLM_MODEL=... \
  bash scripts/run_wholesuite_example.sh /path/to/Dataset-v9/Dataset-v7/dataset
```

## Outputs

`run_dataset_v9.py --out <dir>` writes `v9_shortlist.csv`, `v9_shortlist.json`
and `v9_shortlist.md` (incremental checkpointing; `--resume` skips completed
cases). Per sample:

- `needs_update` / `maintenance_target` — maintenance gate (any changed-row
  verdict says the harness needs an update);
- `fusion_target` / `shortlist_target` — whether the fused / post-checked
  list contains a unit whose file belongs to `target_units` (the sample's own
  harness file);
- `n_units`, `target_units`, per-row verdicts (`rows`), and raw lists
  (`static`, `bm25`, `rag`, `fusion`, `shortlist`, ...).

`eval_three_stages.py` reports Accuracy / Precision / Recall / F1 / F2 at the
three checkpoints (maintenance, fusion without post-check, full MAST after
post-check) under the target-harness-hit criterion.

## Repository structure

```
run_dataset_v9.py     main entry: Dataset-v9 batch run (C/C++ whole-suite)
graph.py              LangGraph pipeline
agents.py             maintenance / localization / fusion / post-check agents
llm_loader.py         chat model loader (OpenAI-compatible / mock)
embedder_loader.py    embedding loader (OpenAI-compatible / hashing)
rag.py                semantic RAG retriever
retriever_builder.py  RAG index builder
test_summarizer.py    C/C++ test-unit discovery + summary
static_analysis/      tree-sitter C/C++ parser, call graph, retriever
lexical_analysis/     BM25 index builder, tests_tmp parser
data_analysis/        metrics calculation
prompts/              original (Java) agent prompts
prompts_c/            C/C++ agent prompts
eval_three_stages.py  maintenance / fusion / post-check metrics
eval_by_type.py       per-degradation-type metrics
eval_by_quadrant.py   label x visibility quadrant metrics
verify_wholesuite.py  offline check of the whole-suite candidate pool
compare_runs.py, merge_percase.py, make_pdf_report.py, md_to_pdf.py, ...
scripts/              example run wrapper
docs/                 design / change notes
```

## License

MPL-2.0 — see [`LICENSE.txt`](LICENSE.txt). Based on MAST by Jingxiong Liu
(<https://github.com/Roy19921010/MAST>).
