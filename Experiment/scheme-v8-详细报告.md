# scheme-v8 实验详细报告

> 目录：dev6 `~/Research/scheme-v8-work`
> provider：`claude_cli`（经 Claude CLI 接入，与 v9 的 `openai_api` 直连网关不同）
> 数据集：Dataset-v9 / V3，48 条（24 阳 / 24 阴）；弃权记失败。

v8 目录下有两个 run：`qwen-1`（完整、已评分）与 `glm-1`（未完成）。

---

## 公共配置（与 v9 流水线同构，仅 provider 不同）

```
engine            = cascade_session（discover → review → timing）
obligation_policy = split_coverage_compatibility
analysis_scope    = change_related
reasoning_effort  = high
function_reading  = whole      program_facts = true
cascade_review    = fork       cascade_extra_rounds = 1
cascade_new_candidate_rounds = 1   cascade_citation_repair = true
whole_review_rounds = 3
budget: max_files=160  max_lines=60000  max_llm_calls=64  timeout=1200s/call
concurrency = 6
inputs  = diff + harness + 整棵项目源码树
provider = claude_cli          ← 与 v9 的差异
```

---

## 1. qwen-1（完整 run）

- 模型：`qwen/qwen3.8-flash`，provider=`claude_cli`；启动 2026-11-16 04:33 UTC；耗时 **10851s**（≈3.01h）。
- 含技术性重试（`technical-retries/`）与重试触发记录（`retry-triggers/`）。

| 口径 | Acc | P | R | 误报率 | 漏报率 | F1 | TP/FP/TN/FN |
|---|---:|---:|---:|---:|---:|---:|---|
| maintenance | 66.7% | 90.0% | 37.5% | 4.2% | 62.5% | 52.9% | 9/1/23/15 |
| temporal | 37.5% | 100% | 33.3% | 0.0% | 66.7% | 50.0% | 4/0/5/8 |
| joint | 66.7% | 90.0% | 37.5% | 4.2% | 62.5% | 52.9% | 9/1/23/15 |

维护未决/确认：阳性 needs_update=9 / satisfied=7 / unknown=8；阴性 needs_update=1 / satisfied=17 / unknown=6。
严格已证实判断准确率 54.2%；已决准确率 76.5%。

> **跨代对比**：同为 qwen3.8-flash，v8（claude_cli）maintenance F1=52.9% 明显高于 v9（openai_api）的 qwen-2 34.5% / qwen-1 15.4%。
> v8-qwen-1 召回 37.5% 远高于 v9 qwen 的 8–21%，且 joint F1（52.9%）也高出一截——
> 说明 **provider 接入方式（claude_cli vs openai_api 网关）对 Qwen 的表现影响显著**，v8 的 claude_cli 路径让 Qwen 更愿意告警、弃权更少（unknown 8 vs v9 的更多）。

---

## 2. glm-1（未完成，无可评分结果）

- 模型：`z-ai/glm-5.3-flash`，provider=`claude_cli`；启动 2026-11-16 03:43 UTC。
- 目录只有 `run_manifest.json` 与 `samples/`（仅 **15/48** 个样本目录），**无 `predictions.json` / `freeze.json`**，即推理未跑完、预测未冻结。
- **无法评分**。推测为被中断/放弃的运行（可能因 glm 经 claude_cli 的稳定性或配额问题）。

---

## 3. v8 小结

- 唯一可用的完整 v8 结果是 **qwen-1（claude_cli）**：maintenance Acc 66.7% / F1 52.9%，是全部 Qwen 配置中最好的，也优于 v9 的 GPT 标准流水线（60.4% / 48.6%）。
- glm-1 未完成，不计入对比。
- v8→v9 的主要工程变化是把模型接入从 `claude_cli` 换成 `openai_api` 直连网关；从 Qwen 的数据看，这次更换**降低**了 Qwen 的召回与整体表现（但 v9 新增了 GPT 与 opus 强制二分类等更强配置）。
