# ReAccept C/C++ Harness · V10 Prompt 对照实验

## 实验设计

使用 C48 的 48 条样本提取经验并聚类，再在 Dataset-v10 的 192 条样本上比较有经验与无经验两组。模型为 DeepSeek V4.1 Flash。192 条包含 48 条训练样本，因此本表属于全量结果，独立泛化评估需单独排除这 48 条。

## 新版 Prompt 的含义

原版要求模型先解释代码变更和 harness 是否需要更新，最后单独输出 yes 或 no。新版通过 `--answer-first` 要求第一行只输出 yes 或 no，随后解释理由。yes 表示需要更新 harness，no 表示无需更新。

两版均可使用作者式首次 YES/NO 解析。首次解析搜索回复中第一个匹配的 yes/no，解释先行时可能提前匹配到解释里的词。代码也保存末行解析，用于诊断解析方式带来的差异。主对照表统一取 metrics.json 的 first 字段。

## 192 条全量结果

| Prompt | 经验 | Accuracy | Precision | Recall | F1 |
| --- | --- | ---: | ---: | ---: | ---: |
| 解释先行 | 无 | 53.65% | 88.89% | 8.33% | 15.24% |
| 解释先行 | 有 | 53.13% | 100% | 6.25% | 11.76% |
| 答案先行 | 无 | 64.58% | 93.75% | 31.25% | 46.88% |
| 答案先行 | 有 | 63.54% | 100% | 27.08% | 42.62% |

原版按末行解析时，无经验 F1 为 41.94%，有经验 F1 为 37.29%，两组各有 191 条有效预测。首次解析下新版的召回率与 F1 提升。当前经验组的 F1 低于各自无经验组。

## 文件

- `ReAccept/run_c48_training.py` 提取 48 条经验并调用第二阶段聚类。
- `ReAccept/run_v10_stage3.py` 实现两种 Prompt、两种经验条件、解析和评测。
- `ReAccept/harness-evaluation/preprocess_cases.py` 从样本整理模型输入。
- `ReAccept/identification-deepseek-2026-12-14/stage2_resumable.py` 为聚类总结脚本。
- `ReAccept/c48-deepseek-training/stage2/` 保存正负经验与聚类结果。
- 两个 `v10-192-stage3*` 目录保存指标、逐条预测和输入审核记录。

## 运行说明

脚本保留原实验相对路径。训练还依赖原始 C48 数据集和 REACCEPT-upstream 的 identification/extract_raw_experiences.py。测试依赖 HarnessSilenceNeed-download/Dataset/Dataset-v10/dataset/cases。需准备对应的数据目录及 Python、OpenAI SDK、tiktoken，训练与聚类还需原脚本所引用的 LangChain、PyTorch、sentence-transformers、scikit-learn 等依赖。通过环境变量 SMARTBRAIN_API_KEY 提供模型凭据。

在包含 ReAccept 和数据目录的工作区中运行

```bash
python ReAccept/run_c48_training.py
python ReAccept/run_v10_stage3.py --preflight
python ReAccept/run_v10_stage3.py
python ReAccept/run_v10_stage3.py --answer-first
python ReAccept/run_v10_stage3.py --report
python ReAccept/run_v10_stage3.py --answer-first --report
```

训练和测试会调用配置的模型服务。已有预测目录支持续跑，复现实验时应使用独立工作区保存新结果。


## 混淆矩阵计数

以下采用首次 YES/NO 解析，阳性表示需要更新 harness。每组均有 192 条有效预测，其中真实阳性和阴性各 96 条。

| Prompt | 经验 | TP | FP | FN | TN | 有效数 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 解释先行 | 无 | 8 | 1 | 88 | 95 | 192 |
| 解释先行 | 有 | 6 | 0 | 90 | 96 | 192 |
| 答案先行 | 无 | 30 | 2 | 66 | 94 | 192 |
| 答案先行 | 有 | 26 | 0 | 70 | 96 | 192 |

- TP 为正确识别的阳性，FP 为误报的阴性。
- FN 为漏报的阳性，TN 为正确识别的阴性。
- Accuracy = (TP + TN) / 有效数。
- Precision = TP / (TP + FP)。
- Recall = TP / (TP + FN)。
- F1 = 2 × TP / (2 × TP + FP + FN)。

### 解释先行的末行解析诊断

| 经验 | 有效数 | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 无 | 191 | 26 | 2 | 70 | 93 | 62.30% | 92.86% | 27.08% | 41.94% |
| 有 | 191 | 22 | 0 | 74 | 95 | 61.26% | 100% | 22.92% | 37.29% |


### 误报率与漏报率

| Prompt | 经验 | FPR | FNR | Specificity |
| --- | --- | ---: | ---: | ---: |
| 解释先行 | 无 | 1.04% | 91.67% | 98.96% |
| 解释先行 | 有 | 0% | 93.75% | 100% |
| 答案先行 | 无 | 2.08% | 68.75% | 97.92% |
| 答案先行 | 有 | 0% | 72.92% | 100% |

FPR = FP / (FP + TN)，FNR = FN / (FN + TP)，Specificity = TN / (TN + FP)。
