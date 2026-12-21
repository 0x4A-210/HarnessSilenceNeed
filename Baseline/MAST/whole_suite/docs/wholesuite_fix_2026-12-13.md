# C/C++ 迁移：从“只进一个 harness”改为“整测试套件 + harness 级身份”

> 日期：2026-12-13
> 修改对象：`_official_clone_nocomp_javaalign/`（当前 javaalign / GPT-6.2-sol 实验实际使用的代码）
> 未改动：`_official_clone/`（对照基线）、`06_MAST_CCpp适配/`（早期快照）、`05_论文原版复现/`（官方 Java 原版）
> 修改前备份：`_official_clone_nocomp_javaalign/_backup_2026-12-13_pristine/`

---

## 1. 你发现的问题

原版 Java MAST 的输入是：

- **一行 = 一个 hunk**；
- 三路分析（RAG / BM25 / static）的候选池 = **整个测试套件的所有 `@Test` 方法**。

C/C++ 迁移版实际上只让**一个 harness** 进入候选池：

- `run_dataset_v9.py` 的 `select_harness_files()` 只复制 `case.json.harness_files` 里列出的文件；
- `collect_c_test_units()` 按**裸函数名** `u["name"]` 去重，而所有 libFuzzer harness 的入口都叫 `LLVMFuzzerTestOneInput`，于是 9 个 harness 只剩 1 个；
- `--max-tests` / `--max-rows` 进一步截断候选池和 hunk；
- 后检 `TestContentFetcher` 也按裸名搜索、取 `matches[0]`，即使预测对了 harness，读到的也可能是另一个 harness 的函数体。

所以：**一个项目有多个 fuzz target / harness 时，除 target 之外的 harness 根本不在候选池里，必然漏检。**

---

## 2. 修改清单

### 2.1 `run_dataset_v9.py` —— 候选池改为整个可见测试套件

新增 `collect_whole_suite_files()`（`run_dataset_v9.py:129`）：

- `input/harness/` 下**所有** test/fuzz 文件（不再只取 `harness_files`）；
- `input/source/` 下所有 `is_c_test_path()` 测试文件（GoogleTest/Catch2/自研 test 目录）；
- 保留项目相对路径作为显示名：`harness/oss-fuzz/...`、`src/tests/...`；
- 同一相对路径同时存在于 source 与 harness 时，以 harness 为准，避免重复候选。

`run_case()` 把整个套件复制到工作目录，并通过 `MAST_C_TEST_FILES`（显示路径 → 实际文件）交给前端；`MAST_C_TEST_DIRS` 仍用于后检定位。

同时：

- `changed_rows()` 恢复 Java 的“**一个 hunk 一行**”语义，不再把同一函数的多个 hunk 合并，也不再只取前 3 个符号（`run_dataset_v9.py:318`）；
- `user_input` 只用 hunk，不再拼接 `Commit subject / File:` 头（后端另有 `changed_source_file` 字段）。
- 默认 `--max-tests 0`、`--max-rows 0`（0 = 不截断）。

### 2.2 `static_analysis/tree.py` —— 唯一身份 + 全套件 + 真正的 fuzz 入口

- `_c_unit_id()`（`tree.py:409`）：单元身份改为 **`测试文件路径#函数名`**，即 Java `Class.method` 的 C/C++ 对应物。
  - 分隔符用 `#`，并消掉 `.`，是为了让原版 metrics/fusion 的 `.split(".")` / `.split("::")` 不会把不同 harness 再次压成同一个名字。
  - 例：`harness/oss-fuzz/libyaml_parser_fuzzer#LLVMFuzzerTestOneInput`。
- `collect_c_test_units()`（`tree.py:586`）：
  - **不再按裸函数名去重**；按 `(文件, 名称, span)` 去重，等价于 Java 的 `(source_file, normalized_content)`；
  - `max_units` 默认 `0`（整套件，不截断）；
  - 支持 `MAST_C_TEST_FILES`（显示路径 + 实际文件），这样工作目录里的文件仍保留项目相对身份。
- 真正的 fuzz 入口判定：只有 `LLVMFuzzerTestOneInput` / `FuzzerTestOneInput` / `TestOneInput` 等入口才算 `fuzz`；**不再把路径含 `fuzz` 的整个文件里的所有函数都当 fuzz 单元**。
- 候选过滤与 Java 对齐：只保留 `fuzz` 入口、GoogleTest/Catch2 块、名字含 test/should/check 或带断言的函数；helper 默认不是候选（此前“任何调用非 libc 的 helper 都进候选”，造成候选池膨胀）。
- `build_call_graph_c()`（`tree.py:729`）：
  - 值改为 `相对路径::unit_id`；
  - 按 Java `collect_called_methods()` 的思路，**递归穿过同一测试文件内的 helper** 再映射到生产函数，修复“harness 只调 helper、helper 才调生产 API”时 static 路完全召回不到的问题。
- `generate_call_graph_c()` 默认 `MAST_C_MAX_TESTS=0`，并使用包含 helper 的完整解析结果建图。

### 2.3 `test_summarizer.py` —— 摘要与 BM25 使用 harness 级身份

`_find_c_test_cases()`：

- `MAST_TEST_NAME` 写入 `unit_id`（不再是裸名）；
- 文档内容增加 `// TEST_FILE:`；
- metadata 增加 `unit_id` / `body`，供后续收集 harness 调用与文件映射；
- 默认 `MAST_C_MAX_TESTS=0`（整套件）。

`run_dataset_v9.py` 在摘要后统一加一行 `Test name: <unit_id>`，保证 RAG 定位 Agent 看到的是可区分的 harness 身份，而不是 9 个同名的 `LLVMFuzzerTestOneInput`。

### 2.4 `agents.py` —— 后检按身份取正确函数体

- `_split_c_identity()`（`agents.py:562`）解析 `文件#函数`，兼容 `~N` 去重后缀；
- `_find_c_method()`（`agents.py:574`）在 C 模式下：
  - 有身份前缀时**只搜对应文件**；
  - 裸名时保留旧的模糊搜索，兼容老数据；
- 新增 `_extract_c_named_block()`（`agents.py:641`），同时支持：
  - 普通 C/C++ 函数；
  - GoogleTest `TEST/TEST_F/TEST_P` 宏块；
  - Catch2/doctest `TEST_CASE/SCENARIO` 块。

这样多个 harness 都导出 `LLVMFuzzerTestOneInput` 时，post-check 不会永远读到文件遍历遇到的第一个 harness。

### 2.5 `eval_three_stages.py` —— 指标口径改为“target harness 命中”

整套件候选后，“shortlist 非空”不再能代表“这个样本的 target harness 被判退化”。新结果增加：

- `harness_files`、`target_units`；
- `maintenance_target`（= needs_update）；
- `fusion_target`、`shortlist_target`、`static_target`、`bm25_target`、`rag_target`、`evidence_target`。

后检/融合阶段改为判断**预测单元是否属于样本自己的 harness 文件**；其他 harness 仍是候选（参与召回），但不是这个样本的答案。旧 CSV 没有这些列时自动退回“列表非空”的旧口径。

### 2.6 BM25 变体

`lexical_analysis/build_bm25_index.py`：C/C++ 默认也使用原版的 **BM25Okapi**；`MAST_BM25_VARIANT=plus` 仅在显式实验时启用，不再在语料 < 50 时自动切换。

### 2.7 新增脚本（不改原脚本）

- `run_gpt62sol_javaalign_wholesuite.sh`：整套件、无截断（`--max-tests 0 --max-rows 0`），输出到独立目录；
- `verify_wholesuite.py`：离线检查每个样本的“全套件 / 所有 fuzz target / target 映射 / 身份唯一性”。

原来的 `run_gpt62sol_javaalign.sh` 一行未动，仍可复现旧口径。

---

## 3. 验证（离线，无 LLM）

```bash
cd _official_clone_nocomp_javaalign
python verify_wholesuite.py --limit 8
```

2026-12-13 实测：

| case | project | 文件数 | 候选单元 | fuzz 入口 | target |
|---|---|---:|---:|---:|---|
| V3-23 | libyaml | 23 | 18 | **9** | `harness/oss-fuzz/libyaml_parser_fuzzer` |
| V3-42 | zlib | 14 | 39 | **11** | `harness/oss-fuzz/example_flush_fuzzer` |
| V3-20 | pugixml | 42 | **448** | **2** | `harness/tests/fuzz_parse` |
| V3-28 | zstd | 47 | 132 | **19** | `harness/tests/fuzz/stream_round_trip` |
| V3-24 | libcbor | 35 | 483 | 1 | `harness/oss-fuzz/cbor_load_fuzzer` |
| V3-22 | cjson | 26 | 183 | 1 | `harness/fuzzing/cjson_read_fuzzer` |
| V3-21 | jansson | 25 | 86 | 3 | `harness/test/ossfuzz/json_pack_unpack_fuzzer` |
| V3-27 | miniz | 11 | 25 | 8 | `harness/tests/uncompress_fuzzer` |

全部 `dup_ids=0`，即所有 harness 都能以唯一身份进入三路。

后检定位也已单独验证：

- `harness/oss-fuzz/libyaml_parser_fuzzer#LLVMFuzzerTestOneInput` → 恰好定位到该文件；
- `src/tests/test_parse#parse_pi_skip` → 正确取到 pugixml 的 `TEST(parse_pi_skip)` 块；
- `src/tests/fuzz_xpath#LLVMFuzzerTestOneInput` → 与 `fuzz_parse` 区分开。

端到端 mock 冒烟（`MAST_LLM_MODE=mock ... --only V3-23 --no-summary`）通过，CSV 已含 `n_units`、`target_units`、`*_target` 字段。

---

## 4. 仍然与原版不完全一致的地方（已确认/保留）

1. **C 模式跳过 `PreAnalysisAgent` 的 LLM 抽取**（`graph.py` 的 `MAST_LANG=c` 分支）。原版让 LLM 从 hunk+文件内容里抽 `changed_source_class/method`；C 版直接用前端映射的 `生产文件 stem` / `函数`。这是语言层适配，且比 LLM 抽取更稳定；但确实不是原版“同一个 LLM 步骤”。
2. **候选测试来自 post-change 的 `input/source`**。Dataset-v9 只提供 M 版本树和 `change.diff`，没有 M^1 的完整树；原版 Java 在 parent commit 上取测试套件。当前用例的库改动通常不涉及测试文件，影响有限；如果要严格 parent 套件，需要先对 `change.diff` 做反向应用。
3. **RAG / BM25 阈值仍保留 C 侧调参默认值**（`MAST_RAG_TOP_K=50`、`MAST_RAG_THRESHOLD=0.01`、`MAST_BM25_TOP_K=10`、`MAST_BM25_MIN_SCORE=0.1`），而原版 Java 默认是 250/0.5、5/50。这是语料规模/打分尺度差异，不是流程差异；可用环境变量改回原值。
4. **C 侧单元过滤仍是启发式**（`TEST` 宏、`LLVMFuzzerTestOneInput`、名字含 test/should/check、断言宏）。C 没有 `@Test` 注解，这是无法消除的语言差异。
5. **`06_MAST_CCpp适配/` 未改**。按根 README 和 `09_官方原版_vs_C_Cpp适配_修改对照.md`，那是 2026-11-18 的早期快照，当前实验走的是本目录。若你希望 06 也按同一方案修，我可以再做一版（备份已留）。

---

## 5. 如何运行

离线检查（不花 LLM）：

```bash
cd _official_clone_nocomp_javaalign
python verify_wholesuite.py --limit 8
```

整套件正式跑（GPT-6.2-sol / 360 网关，沿用原脚本的环境变量）：

```bash
cd _official_clone_nocomp_javaalign
bash run_gpt62sol_javaalign_wholesuite.sh
```

旧口径复现（只跑 case 指定 harness、有 8/6 截断）：

```bash
cd _official_clone_nocomp_javaalign
bash run_gpt62sol_javaalign.sh
```

如果只是想先看候选池规模、不跑 LLM：

```bash
python run_dataset_v9.py --limit 1 --no-summary --max-tests 0 --max-rows 0 \
  --out dataset_results/_dryrun --only V3-23
```
