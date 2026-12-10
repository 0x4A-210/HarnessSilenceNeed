# MAST (Multi-agent Multi-source Test Maintenance)

MAST is a multi-agent llm framework for solving the task of test maintenance by using semantic, lexical and static code analysis with a fusion agent and post-check mechanism.

## Overview of repo structure

Input data preparation code is in the **git_diff_info_process** folder. Semantic, lexical and static analysis code are in **retriever_builder.py**, **lexical_analysis** folder and **static_analysis** folder respectively. The agent definitions are in **agent.py** with their prompts situated at **prompts** folder. The graph architecture is in **graph.py**, there is also a automatically generated LangGraph chart saved at **graph.png** (you will notice that there are additional nodes under development, which are not mentioned in our paper.). The main file is **batch_main.py** and when running commits in batch the **batch_main.py** is invoked by the **run_analyze_all_excel.py** file.

For questions, please contact liujing@chalmers.se. 

N.B. You need to change the llm_loader.py and embedder_loader.py file where these 2 files are loading the llm used and the embedding model used for this tool since the original code is implemented based on Ericsson infrastructure. However, it is very similar to the placeholder code I put in these 2 files, so very minimal changes should make it work. Revelant changes might also be made in retriever_builder.py and test_summarizer.py since these are the files that import from the previous 2 files. This tool's parser now deals with maven structured java repos only, which means your java repo or module should have src/main, src/test structure inside.


## Environment set up

The environment for running this repo is stored in pyproject.toml file. The requirement regarding the Ericsson AI  infrastructure is removed, so users might need to add more.


## How to run

1. Remove all the RAG embeddings, callgraphs and bm25 dbs, past results from the code base for processing a new repo unless you want to reuse the them (e.g., during reruns of the same commit):
```
rm -rvf git_diff_info_process/input_excels/*.xlsx
rm -rvf git_diff_info_process/GroundTruth_modified_test/*
rm -rvf lexical_analysis/bm25_index*
rm -rvf RAG_Embeddings/
rm -rvf Test_Summaries/summaries_of_test_*
rm -rvf static_analysis/call_graph_*
mkdir RAG_Embeddings
find result_collection -mindepth 1 ! -name "overall_report.py" ! -name "denoise.py" -delete
```

2. Git clone the target repo, which is the java repo you want to analyze.

3. Go inside the newly cloned target repo, run the following cmd so that all commit ids are extracted. E.g., the cmd below extract the ids of all commits since 2001-01-01 that have changes in both src/main and src/test folders (if the java repo is maven structured). The commit ids are saved in a txt file. 


```
git log master --since="2001-01-01T00:00:00Z" --reverse --no-merges \
    --pretty=format:"COMMIT:%H" --name-only \
    -- "src/main/java" "src/test/java" \
    | awk '
    /^COMMIT:/ { 
        if (hash && has_main && has_test) print hash
        hash = substr($0, 8)
        has_main = 0
        has_test = 0
    }
    /^src\/main\/java\// { has_main = 1 }
    /^src\/test\/java\// { has_test = 1 }
    END { if (hash && has_main && has_test) print hash }
    ' > commit_ids.txt
```

4. Copy these commit ids to **git_diff_info_process/commit_ids.txt**, you might need to manually remove commits gathered from step 3 since often there are noises (commits that have test methods changes not relevant to production code changes, e.g., linting changes.)

5. Go to **git_diff_info_process** folder, and run the following bash to generate all input excel files:
```
./run_all_commits.sh <TARGET JAVA REPO>
```
N.B., by default we are processing the master branch, in case you need to process other branch, change the branch name in **git_diff_info_process/diff_generator.py**

6. Go to **batch_main.py**, change repository_directory to the target repo, specify the **module_path** if the target repo is multi-module, and change the **glob_pattern_test** if necessary 

7. Run over all commits:
```
time  ./run_analyze_all_excel.sh git_diff_info_process/commit_ids.txt >debug.txt
```

8. Results are saved in **result_collection** folder, with console output, data analysis, reports for each commit id, to get overall aggregated result over all commit ids, run the following script in the folder:
```
python3 overall_report.py
```

## C/C++ mode

The Java pipeline is unchanged. Switching on `MAST_LANG=c` makes the same
three-route MAST workflow (semantic RAG, lexical BM25, static call graph)
operate on C/C++ test functions / fuzz harnesses instead of Java `@Test`
methods:

- `static_analysis/tree.py` builds a function-level call graph
  (`FileStem.function -> [test names]`) from tree-sitter `c`/`cpp`.
- `test_summarizer.py` discovers fuzz entries (`LLVMFuzzerTestOneInput`),
  GoogleTest `TEST*`, Catch2 `TEST_CASE`/`SCENARIO`, assertion-bearing test
  functions and harness helpers.
- `lexical_analysis/` and `retriever_builder.py` consume the same
  `tests_tmp.txt` / summaries, so the lexical and semantic routes work as-is
  (with env knobs for small corpora).
- `agents.py` / `graph.py` use the `prompts_c/` language-level prompt
  counterparts; the pre-analysis step uses the hunk-derived changed
  file-stem/function instead of asking an LLM to extract Java classes.

Relevant environment variables:

| variable | meaning |
|---|---|
| `MAST_LANG=c` | select the C/C++ language layer |
| `MAST_C_TEST_DIRS` | explicit test/harness directories (`;`-separated) |
| `MAST_C_PROD_FILES` | explicit production files for the static map (`;`-separated) |
| `MAST_WORK_KEY` | key for call-graph / BM25 / summary artifacts (no git needed) |
| `MAST_C_MAX_TESTS` | cap on harness functions per run |
| `MAST_LLM_MODE` | `openai` (any OpenAI-compatible endpoint) or `mock` (offline) |
| `MAST_EMBEDDING_MODE` | `openai` or `hashing` (offline) |
| `API_KEY` / `API_BASE_URL` / `MAST_LLM_MODEL` | chat endpoint |
| `EMBEDDING_API_KEY` / `EMBEDDING_BASE_URL` / `EMBEDDING_MODEL` | embedding endpoint |

### Run on the harness-degradation dataset (v9/v7)

`run_dataset_v9.py` feeds each sample (`input/source`, `input/harness`,
`input/change.diff`) through the same graph and writes a shortlist of harness
functions that need maintenance:

```
python run_dataset_v9.py \
    --dataset ../Dataset-v9/Dataset-v7/dataset \
    --out dataset_results/v9
```

Outputs: `v9_shortlist.csv`, `v9_shortlist.json`, `v9_shortlist.md`
(per-sample `needs_update` gate + post-checked shortlist of harness
functions and the harness files they live in). Useful knobs: `--limit`,
`--only V3-01,V3-30`, `--max-tests`, `--max-rows`, `--no-summary`.
Set `MAST_LLM_MODE=mock MAST_EMBEDDING_MODE=hashing` for a fully offline
smoke run.


