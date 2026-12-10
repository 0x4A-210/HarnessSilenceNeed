# HarnessSilenceNeed 实验结果总览

> 数据来源：开发机 dev6 `~/Research/scheme-v9-work` 与 `~/Research/scheme-v8-work`
> 整理日期：2026-12-04
> 评分方式：所有指标均由各方案自带评测器 `scheme-v9 evaluate`（只对冻结预测重算、**不重新调用模型**）产出；缺少 `evaluation/` 的 run 由本次用同一评测器补算，opus 合并结果用方案自带的指标函数（`three_metrics` / `maintenance_resolution`）复算并与既有《总报告》交叉验证一致（39/48）。

---

## 1. 任务与数据集

**任务**：给定一次库代码变更（diff）后，静态判断对应的 fuzz 测试 harness **是否需要更新**（以及若需要，缺口是否为"本次变更引入"）。

**数据集**：Dataset-v9 / V3，共 **48 条样本 = 24 阳性（需更新）+ 24 阴性（不需更新）**。两个方案目录使用同一份真值（`private/ground_truth.json`）。

分层维度：

| 维度 | 取值 | 构成 |
|---|---|---|
| 退化类型 degradation_type | api / configuration / input_format / lifecycle / mix / state | 每型 4 阳 + 4 阴 = 8 条 |
| 缺口可见性 need_visibility | explicit（显式）/ silent（隐式） | 各 12 阳 + 12 阴 = 24 条 |

**三个评测口径（head）**：

- **maintenance（阳性/阴性）**：是否告警需要更新。`needs_update` 记为告警，`unknown` 记为未告警。
- **temporal（本次/非本次）**：仅对有时间真值的真实阳性评估缺口是否"本次引入"。
- **joint（综合严格口径）**：端到端严格——阳性须既告警且时间归因正确，阴性须不告警。

> **重要口径**：**弃权（unknown）一律记为失败**。独立测试集泛化结论不适用于此开发集。

---

## 2. 公共实验配置（v8 / v9 流水线共用）

| 配置项 | 值 |
|---|---|
| 引擎 engine | `cascade_session`（多轮级联：discover → review → timing） |
| 义务策略 obligation_policy | `split_coverage_compatibility` |
| 分析范围 analysis_scope | `change_related` |
| 推理强度 reasoning_effort | `high` |
| 函数读取 function_reading | `whole`（整函数）；`program_facts=true` |
| 级联设置 | `cascade_review=fork`，`extra_rounds=1`，`new_candidate_rounds=1`，`citation_repair=true`，`whole_review_rounds=3` |
| 预算 budget | `max_files=160`，`max_lines=60000`，`max_llm_calls=64`，单次调用 `timeout=1200s` |
| 并发 concurrency | 6 |
| 输入 inputs | diff + harness + **整棵项目源码树** |
| System prompt | "You are a static code reviewer for software maintenance: you decide whether a fuzz-testing harness must be updated after a library change…" |

**两代方案的关键差异**：

| | 模型接入方式 provider | 网关 |
|---|---|---|
| **scheme-v8** | `claude_cli` | 经 Claude CLI |
| **scheme-v9** | `openai_api` | `https://api.360.cn/v1` |

**基线（naive）差异**：朴素单轮（直接一次 chat completion），**只给 diff+harness、不给源码**，强制二分类（无弃权），且**只有 maintenance 一个口径**。

---

## 3. 全部实验结果对比

> 格式：准确率 Acc / 精确率 P / 召回率 R / F1；括号为 TP/FP/TN/FN。P 为 N/A 表示无任何告警导致精确率无定义。

### 3.1 maintenance（阳性/阴性——是否需要更新）核心指标

| 方案 | 模型 | 变体 | Acc | P | R | F1 | TP/FP/TN/FN | 耗时 |
|---|---|---|---:|---:|---:|---:|---|---:|
| **基线 naive-gpt-1** | gpt-6.1-sol | 朴素单轮·无源码 | **70.8%** | 91.7% | 45.8% | **61.1%** | 11/1/23/13 | 133s |
| scheme-v9 gpt-1 | gpt-6.1-sol | 标准流水线 | 60.4% | 69.2% | 37.5% | 48.6% | 9/4/20/15 | 8813s |
| scheme-v9 gpt-cliemu-1 | gpt-6.1-sol | +CLI 模拟 | 50.0% | 50.0% | 12.5% | 20.0% | 3/3/21/21 | 5957s |
| scheme-v9 gpt-cliemu-2 | gpt-6.1-sol | +CLI 模拟 | 58.3% | 100% | 16.7% | 28.6% | 4/0/24/20 | 5250s |
| scheme-v9 qwen-1 | qwen3.8-flash | 标准流水线 | 54.2% | 100% | 8.3% | 15.4% | 2/0/24/22 | 11098s |
| scheme-v9 qwen-2 | qwen3.8-flash | 标准流水线 | 60.4% | 100% | 20.8% | 34.5% | 5/0/24/19 | 10535s |
| **scheme-v9 opus-forcebin（合并）** | opus-5-5 | 强制二分类·3轮合并 | **81.3%** | **89.5%** | **70.8%** | **79.1%** | **17/2/22/7** | 14429s |
| scheme-v8 qwen-1 | qwen3.8-flash | claude_cli | 66.7% | 90.0% | 37.5% | 52.9% | 9/1/23/15 | 10851s |

### 3.2 temporal（本次/非本次——时间归因）

| 方案 | Acc | P | R | F1 | TP/FP/TN/FN |
|---|---:|---:|---:|---:|---|
| scheme-v9 gpt-1 | 33.3% | 100% | 33.3% | 50.0% | 4/0/4/8 |
| scheme-v9 gpt-cliemu-1 | 4.2% | 100% | 8.3% | 15.4% | 1/0/0/11 |
| scheme-v9 gpt-cliemu-2 | 16.7% | 100% | 16.7% | 28.6% | 2/0/2/10 |
| scheme-v9 qwen-1 | 0.0% | N/A | 0.0% | 0.0% | 0/0/0/12 |
| scheme-v9 qwen-2 | 12.5% | 100% | 8.3% | 15.4% | 1/0/2/11 |
| **scheme-v9 opus-forcebin（合并）** | **66.7%** | 90.0% | 75.0% | **81.8%** | 9/1/7/3 |
| scheme-v8 qwen-1 | 37.5% | 100% | 33.3% | 50.0% | 4/0/5/8 |

### 3.3 joint（综合严格口径——端到端）

| 方案 | Acc | P | R | F1 | TP/FP/TN/FN |
|---|---:|---:|---:|---:|---|
| scheme-v9 gpt-1 | 58.3% | 66.7% | 33.3% | 44.4% | 8/4/20/16 |
| scheme-v9 gpt-cliemu-1 | 45.8% | 25.0% | 4.2% | 7.1% | 1/3/21/23 |
| scheme-v9 gpt-cliemu-2 | 58.3% | 100% | 16.7% | 28.6% | 4/0/24/20 |
| scheme-v9 qwen-1 | 50.0% | N/A | 0.0% | 0.0% | 0/0/24/24 |
| scheme-v9 qwen-2 | 56.3% | 100% | 12.5% | 22.2% | 3/0/24/21 |
| **scheme-v9 opus-forcebin（合并）** | **79.2%** | 88.9% | 66.7% | **76.2%** | 16/2/22/8 |
| scheme-v8 qwen-1 | 66.7% | 90.0% | 37.5% | 52.9% | 9/1/23/15 |

---

## 4. 关键结论

1. **opus-5-5 + 强制二分类（强制逼出判定、消除弃权）是全场最强**：maintenance F1=79.1%、joint F1=76.2%，显著优于所有其他配置。它是唯一在高召回（70.8%）同时维持高精确率（89.5%）的配置。
2. **弃权是中小模型掉分的主因**：gpt/qwen 流水线精确率普遍很高（多为 100%），但召回率极低（8–38%）——它们倾向于"看不确定就不告警"，被大量 unknown 拖垮。强制二分类把弃权逼成判定，是 opus 领先的直接原因。
3. **朴素基线反而比同模型的 GPT 流水线 maintenance 更高**（naive-gpt-1 Acc 70.8% vs v9-gpt-1 60.4%）。原因见各详细报告：很多阳性缺口要靠**源码/构建/运行**才看得见，而朴素只有 diff+harness——它的"高分"部分来自对显式缺口的保守告警与数据集构成，并非真正更强的推理；流水线虽然看到源码，却在隐式缺口上系统性漏报。这是本研究的核心张力。
4. **CLI 模拟（agent_turns=1）对 GPT 没有带来增益**，两次运行均低于标准 GPT 流水线。
5. **分层规律**（见详细报告）：显式缺口比隐式缺口更易检出；opus 在显式阳性上 11/12 近乎全中，隐式仍只有 6/12。误报（阴性被误告警）集中在 configuration/api/state 型。

---

## 5. 本目录文件

| 文件 | 内容 |
|---|---|
| `README_总览.md` | 本文件：任务、数据集、公共配置、全部对比表、结论 |
| `scheme-v9-详细报告.md` | v9 全部 run 的逐项配置、三头指标、分层统计 |
| `scheme-v8-详细报告.md` | v8 run（qwen-1 完整；glm-1 未完成） |
| `baseline-naive-详细报告.md` | 朴素基线指标与分层；opus 探针说明 |

---

## 6. 结果边界与说明

- 所有结果来自**同一开发数据集（48 条）**，不能作为独立测试集的泛化结论。
- **弃权（unknown）一律记为失败**；各方案"失败"的性质不同（判反 / 模型弃权 / 网关基础设施失败），横比时需注意。
- **opus-forcebin 为 3 轮合并结果**：首轮 `opus-forcebin-1` 因网关/配额失败遗留大量未完成案例（单轮仅 Acc 52.1%、tp=2），`opus-forcebin-2`（重试 28 条失败案例）与 `opus-forcebin-r4`（再重试 4 条）按"每案取最新成功判定"覆盖合并，最终 48 条全部有判定、0 网关遗留。**合并结果才代表 opus 的真实能力**。
- scheme-v8 `glm-1`（glm-5.3-flash）只跑了 15/48 且未冻结预测，属**未完成**，无可评分结果。
- naive `opus-v312-nlohmann`（1 条）与 `naive-trace-opus`（4 条）为少量案例探针，样本太少不做指标统计。
