# scheme-v9 实验详细报告

> 目录：dev6 `~/Research/scheme-v9-work`
> provider：`openai_api`（网关 `https://api.360.cn/v1`）
> 数据集：Dataset-v9 / V3，48 条（24 阳 / 24 阴）；弃权记失败。
> 指标口径：maintenance（阳/阴）、temporal（本次/非本次）、joint（综合严格）。

本目录共 6 个完整 48 条推理 run 与 1 组基线（基线见 `baseline-naive-详细报告.md`）。
缺少 `evaluation/` 的 run（cliemu-1、cliemu-2、opus-forcebin-1）由本次用方案自带 `scheme-v9 evaluate` 补算（不重新调模型）；opus 合并结果用方案自带指标函数复算。

---

## 公共配置（所有 v9 run 一致，除下方差异列）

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
provider = openai_api  (base_url = https://api.360.cn/v1)
```

各 run 差异：

| run | 模型 model | 特有配置 | structured_output_mode |
|---|---|---|---|
| v9-gpt-1 | `codex-ccmax/gpt-6.1-sol` | — | json_schema |
| v9-qwen-1 | `qwen/qwen3.8-flash` | — | json_schema |
| v9-qwen-2 | `qwen/qwen3.8-flash` | — | json_schema |
| v9-gpt-cliemu-1 | `codex-ccmax/gpt-6.1-sol` | `cli_emulation`（envelope=cli-envelope.json，`agent_turns=1`） | json_schema |
| v9-gpt-cliemu-2 | `codex-ccmax/gpt-6.1-sol` | `cli_emulation`（同上） | json_schema |
| opus-forcebin-1/2/r4 | `anthropic-ccmax/claude-opus-5-5` | `cascade_force_binary=true`（强制二分类，消除弃权） | tool_auto |

---

## 1. v9-gpt-1（GPT 标准流水线）

- 模型：`codex-ccmax/gpt-6.1-sol`；启动 2026-11-17 06:03 UTC；耗时 **8813s**（≈2.45h）。

| 口径 | Acc | P | R | 误报率 | 漏报率 | F1 | TP/FP/TN/FN |
|---|---:|---:|---:|---:|---:|---:|---|
| maintenance | 60.4% | 69.2% | 37.5% | 16.7% | 62.5% | 48.6% | 9/4/20/15 |
| temporal | 33.3% | 100% | 33.3% | 0.0% | 66.7% | 50.0% | 4/0/4/8 |
| joint | 58.3% | 66.7% | 33.3% | 16.7% | 66.7% | 44.4% | 8/4/20/16 |

维护未决/确认：阳性 needs_update=9 / satisfied=3 / unknown=12；阴性 needs_update=4 / satisfied=14 / unknown=6。严格已证实判断准确率 47.9%。

分层（检出数/总数；阴性列为误报数/总数）：

| | api | configuration | input_format | lifecycle | mix | state |
|---|---|---|---|---|---|---|
| 阳性检出 | 2/4 | 1/4 | 2/4 | 1/4 | 2/4 | 1/4 |
| 阴性误报 | 1/4 | 2/4 | 1/4 | 0/4 | 0/4 | 0/4 |

| 可见性 | 阳性检出 | 阴性误报 |
|---|---|---|
| explicit 显式 | 4/12 | 3/12 |
| silent 隐式 | 5/12 | 1/12 |

---

## 2. v9-gpt-cliemu-1 / cliemu-2（GPT + CLI 模拟）

- 模型：`codex-ccmax/gpt-6.1-sol` + `cli_emulation`（agent_turns=1）。
- cliemu-1 耗时 **5957s**，cliemu-2 耗时 **5250s**。

**cliemu-1**

| 口径 | Acc | P | R | F1 | TP/FP/TN/FN |
|---|---:|---:|---:|---:|---|
| maintenance | 50.0% | 50.0% | 12.5% | 20.0% | 3/3/21/21 |
| temporal | 4.2% | 100% | 8.3% | 15.4% | 1/0/0/11 |
| joint | 45.8% | 25.0% | 4.2% | 7.1% | 1/3/21/23 |

**cliemu-2**

| 口径 | Acc | P | R | F1 | TP/FP/TN/FN |
|---|---:|---:|---:|---:|---|
| maintenance | 58.3% | 100% | 16.7% | 28.6% | 4/0/24/20 |
| temporal | 16.7% | 100% | 16.7% | 28.6% | 2/0/2/10 |
| joint | 58.3% | 100% | 16.7% | 28.6% | 4/0/24/20 |

cliemu-2 分层（阳性检出/阴性误报）：api 1/0、configuration 1/0、input_format 0/0、lifecycle 0/0、mix 2/0、state 0/0；显式 3/0、隐式 1/0。

> 结论：CLI 模拟（单轮 agent）对 GPT **未带来增益**，两次均低于 v9-gpt-1 标准流水线。

---

## 3. v9-qwen-1 / qwen-2（Qwen 标准流水线）

- 模型：`qwen/qwen3.8-flash`。qwen-1 耗时 **11098s**，qwen-2 耗时 **10535s**。

**qwen-1**

| 口径 | Acc | P | R | F1 | TP/FP/TN/FN |
|---|---:|---:|---:|---:|---|
| maintenance | 54.2% | 100% | 8.3% | 15.4% | 2/0/24/22 |
| temporal | 0.0% | N/A | 0.0% | 0.0% | 0/0/0/12 |
| joint | 50.0% | N/A | 0.0% | 0.0% | 0/0/24/24 |

**qwen-2**

| 口径 | Acc | P | R | F1 | TP/FP/TN/FN |
|---|---:|---:|---:|---:|---|
| maintenance | 60.4% | 100% | 20.8% | 34.5% | 5/0/24/19 |
| temporal | 12.5% | 100% | 8.3% | 15.4% | 1/0/2/11 |
| joint | 56.3% | 100% | 12.5% | 22.2% | 3/0/24/21 |

qwen-2 分层（阳性检出/阴性误报）：api 1/0、configuration 1/0、input_format 1/0、lifecycle 0/0、mix 2/0、state 0/0；显式 2/0、隐式 3/0。

> 结论：Qwen 零误报但召回极低（8–21%），几乎从不告警；两次运行中 qwen-2 略优。temporal/joint 近乎全空。

---

## 4. opus-forcebin（opus-5-5 + 强制二分类）★全场最强

- 模型：`anthropic-ccmax/claude-opus-5-5`，`cascade_force_binary=true`，`structured_output_mode=tool_auto`。
- **3 轮合并**：`opus-forcebin-1`（全 48 条，8433s）→ `opus-forcebin-2`（重试首轮失败的 28 条，5202s）→ `opus-forcebin-r4`（再重试 4 条，794s）。按"每案取最新成功判定"覆盖合并，最终 48 条全部有判定、**0 弃权、0 网关遗留**。合计耗时约 **14429s**。

**合并后最终结果（代表 opus 真实能力）：**

| 口径 | Acc | P | R | 误报率 | 漏报率 | F1 | TP/FP/TN/FN |
|---|---:|---:|---:|---:|---:|---:|---|
| maintenance | **81.3%** | 89.5% | 70.8% | 8.3% | 29.2% | **79.1%** | 17/2/22/7 |
| temporal | 66.7% | 90.0% | 75.0% | — | — | **81.8%** | 9/1/7/3 |
| joint | **79.2%** | 88.9% | 66.7% | 8.3% | 33.3% | **76.2%** | 16/2/22/8 |

> 与既有《总报告_v9gpt1_vs_naivegpt1.md》的合并四象限（阳成功 17 / 阳失败 7 / 阴成功 22 / 阴失败 2 = 39/48）**完全一致**，合并逻辑经交叉验证无误。

分层（阳性检出/阴性误报）：

| | api | configuration | input_format | lifecycle | mix | state |
|---|---|---|---|---|---|---|
| 阳性检出 | 3/4 | 3/4 | 2/4 | 3/4 | 4/4 | 2/4 |
| 阴性误报 | 1/4 | 0/4 | 0/4 | 0/4 | 0/4 | 1/4 |

| 可见性 | 阳性检出 | 阴性误报 |
|---|---|---|
| explicit 显式 | **11/12** | 1/12 |
| silent 隐式 | 6/12 | 1/12 |

**参考：opus-forcebin-1 单轮（未合并）**——maintenance Acc 52.1% / P 66.7% / R 8.3% / F1 14.8%（tp2/fp1/tn23/fn22）。该单轮被大量网关/配额失败拖垮，**不代表模型能力**，仅作合并前对照。

---

## 5. v9 汇总排名（按 maintenance F1）

1. opus-forcebin（合并）**79.1%** ★
2. gpt-1 48.6%（但精确率 69.2% 偏低、误报 4 条最多）
3. qwen-2 34.5%
4. gpt-cliemu-2 28.6%
5. gpt-cliemu-1 20.0%
6. qwen-1 15.4%

> 按 **joint F1**：opus-forcebin 76.2% ≫ gpt-1 44.4% > cliemu-2 28.6% ≈ qwen-2 22.2% > cliemu-1 7.1% > qwen-1 0%。opus 在所有口径上都是压倒性领先。
