# MAST — C/C++ fuzz harness variants

MAST (Multi-agent Multi-source Test Maintenance) 在
Harness Degradation Dataset v9 上的 C/C++ 实现，包含两个变体：

| 目录 | 说明 |
|---|---|
| [`target_harness_only/`](target_harness_only/) | **只分析样本自己的 target harness**：候选池仅包含 `case.json` 中 `harness_files` 指定的 harness（nocomp / 不压不截、javaalign 最小改动 prompt） |
| [`whole_suite/`](whole_suite/) | **分析所有可见 harness**：候选池为该样本输入快照中全部测试 / harness 文件（`input/harness/` 下全部 harness + `input/source/` 中项目自身测试树），但**结果与指标只统计 target harness 命中** |

两个变体共享同一套 MAST 流程（语义 RAG / 词法 BM25 / 静态调用图三路检索 → fusion →
post-check）与 `prompts_c/`；差别在于候选池范围与统计口径。

## target_harness_only

- 说明：`target_harness_only/README.md`（上游 MAST README，含 C/C++ mode 说明）与
  `target_harness_only/README_VARIANT.md`（本变体说明）。
- 运行入口：`run_nocomp_javaalign.sh`、`run_gpt62sol_javaalign.sh`。

## whole_suite

- 说明：`whole_suite/README.md`；改造细节：`whole_suite/docs/wholesuite_fix_2026-12-13.md`。
- 候选池 = `input/harness/` 下全部 harness + `input/source/` 中测试文件；
  unit id = `路径#函数名`（保证多个 `LLVMFuzzerTestOneInput` 可区分）；默认不截断
  （`--max-tests 0 --max-rows 0`）。
- 指标口径（harness-target 命中）：输出列表中出现属于该样本自己 harness 文件
  （`target_units`）的任意函数即判 predicted positive（字段 `maintenance_target` /
  `fusion_target` / `shortlist_target`）；其他 harness 的函数不计入。
- 运行入口：

  ```bash
  python verify_wholesuite.py          # 离线检查候选池（不调用 LLM）
  python run_dataset_v9.py --dataset <dataset> --out dataset_results/v9_wholesuite \
      --max-tests 0 --max-rows 0 --resume
  python eval_three_stages.py --out dataset_results/v9_wholesuite
  ```

  或使用 `whole_suite/scripts/run_wholesuite_example.sh`。
