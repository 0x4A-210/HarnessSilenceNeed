# 基线（naive 朴素方法）详细报告

> 目录：dev6 `~/Research/scheme-v9-work/baseline/`
> 数据集：Dataset-v9 / V3，48 条（24 阳 / 24 阴）。

**朴素方法定义**：直接一次 chat completion 问"harness 是否需要更新"，强制二分类（无弃权）。
- 输入：**只给 `change.diff` + harness，不给项目源码**（diff 上限 204800 B，harness 上限 102400 B）。
- 丢弃了流水线的全部机制：obligation_ledger、obligation_packets、evidence_store、citation_verification、scope_closure、five_premise_gate、multi_turn_cascade、project_source。
- **只有 maintenance 一个口径**（无 temporal / joint）。

---

## 1. naive-gpt-1（完整基线，48 条）★主基线

- 模型：`codex-ccmax/gpt-6.1-sol`；method=`naive_single_question`；耗时 **133s**。
- 有 3 条输入因超限被截断：case-3a2f77555482、case-8e17f102011e、case-9362b95da229。

| 口径 | Acc | P | R | 误报率 | 漏报率 | F1 | TP/FP/TN/FN |
|---|---:|---:|---:|---:|---:|---:|---|
| maintenance（全 48） | 70.8% | 91.7% | 45.8% | 4.2% | 54.2% | 61.1% | 11/1/23/13 |
| maintenance（仅未截断 45 条） | 68.9% | 90.9% | 43.5% | 4.5% | 56.5% | 58.8% | 10/1/21/13 |

分层（检出数/总数；阴性列为误报数/总数）：

| | api | configuration | input_format | lifecycle | mix | state |
|---|---|---|---|---|---|---|
| 阳性检出 | 2/4 | 1/4 | 2/4 | 3/4 | 2/4 | 1/4 |
| 阴性误报 | 0/4 | 0/4 | 0/4 | 0/4 | 1/4 | 0/4 |

| 可见性 | 阳性检出 | 阴性误报 |
|---|---|---|
| explicit 显式 | 7/12 | 1/12 |
| silent 隐式 | 4/12 | 0/12 |

---

## 2. 为什么朴素基线 maintenance 反而不低？

这是本研究的核心张力。naive-gpt-1 的 maintenance（70.8% / F1 61.1%）**高于同模型的 v9-gpt-1 流水线（60.4% / F1 48.6%）**，但这**不代表朴素方法更强**：

- 朴素几乎零误报（fp=1），因为它对阴性保守地回答"无需更新"；数据集恰有 24 条阴性，答对阴性就能撑起准确率。
- 它的漏报很系统化：很多**阳性缺口要靠项目源码 / 构建 / 运行状态**才看得见（如 harness 编译不过、宏分支未编入、调用生命周期导致路径跑不到），而朴素只有 diff+harness、**看不到源码**，于是对这些阳性一律判"无需更新"。
- 《总报告》与 `naive-错误分析-corrected.md` 的逐条分析表明：朴素在显式阳性上还能靠 diff 文本蒙对一部分（7/12），在隐式阳性上大量漏报（4/12）。

**对照 opus-forcebin（看得到整棵源码树 + 强制判定）**：maintenance 81.3% / F1 79.1%，召回 70.8% 远超朴素的 45.8%——说明"**给源码 + 强模型 + 消除弃权**"才是正确方向；朴素的高分是数据构成与保守策略的产物。

---

## 3. opus 朴素探针（样本太少，不做指标）

| 探针 | 模型 | method | 案例数 | 说明 |
|---|---|---|---|---|
| naive-opus-v312-nlohmann | opus-5-5 | naive_single_question_with_traceable_process | **1**（V3-12 nlohmann-json） | 单案例探针，验证"可追溯过程"变体的输出格式；耗时 159s |
| naive-trace-opus | opus-5-5 | naive_single_question_with_traceable_process | **4** | 少量案例探针；耗时 113s |
| trial | gpt-6.1-sol | naive_single_question | 1 | 流程冒烟测试；耗时 6s |

这些均为开发过程中的探针/冒烟，案例数 1–4，不足以计算有意义的 Acc/P/R/F1，故不纳入对比。

---

## 4. 基线小结

- 可用的完整基线只有 **naive-gpt-1（48 条）**：maintenance Acc 70.8% / F1 61.1%。
- 它是横比里的"便宜且保守"的对照：133s vs 流水线数小时，但只看 diff+harness、无时间/综合口径、对隐式阳性系统性漏报。
- 研究结论应以"**流水线（尤其 opus 强制二分类）在看到源码后能把召回从 46% 提到 71%，且维持高精确率**"为主线，而非被朴素基线的名义准确率误导。
