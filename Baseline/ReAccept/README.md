# REACCEPT 在 C/C++ Harness 维护判断上的迁移实验

使用 [REACCEPT](https://github.com/Timiyang-ai/REACCEPT/tree/a09be59374bb1e1f3453ea35b2146eefbff726f5/identification) 的识别流程。第三次 DeepSeek 修改版从 Java 训练集提炼经验，再将规则改写为 C/C++ 表述。评测使用 48 条开发集，正负各 24 条。正例表示需要维护。未使用 192 条全量集。

## 离线复核

进入 Baseline/ReAccept 后运行 `python run.py`。只需 Python 3.11 标准库，逐条读取 results 下的原始回答，复算首次 YES/NO 和混淆矩阵。labels.json 仅供评估，selected_inputs 保存实际入模的生产代码片段和旧 harness。每组目录包含 predictions.jsonl、case_results.csv、metrics.json。

| 组别 | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| original 原始 Java 经验 | 0 | 0 | 24 | 24 | 50.00% | 0* | 0% | 0% |
| transferred 迁移经验 | 2 | 1 | 22 | 23 | 52.08% | 66.67% | 8.33% | 14.81% |
| transferred_answer_first 迁移经验、先回答 | 7 | 2 | 17 | 22 | 60.42% | 77.78% | 29.17% | 42.42% |

*原始组未预测正例，Precision 按脚本记为 0。前两组先解释后回答，解释中的 no 可能被误读。第二组改用末行解析得到 F1 43.75%，属于同一批输出的诊断统计。第三组单独重跑，只改变回答顺序。数据规模较小。

## 运行第三阶段

建议新建 Python 3.11 虚拟环境。安装依赖后在当前进程的环境变量 SMARTBRAIN_API_KEY 中配置 360 网关密钥。脚本不自动加载 .env。以下三条预测命令会把样本和经验发送至 https://api.360.cn/v1，产生 API 费用。模型为 deepseek/deepseek-v4.1-flash，温度 0，输出上限 4096。结果写入 runs 下各组目录，重复运行会跳过已保存的样本。

```sh
python -m pip install -r requirements.txt
python run.py original
python run.py transferred
python run.py transferred_answer_first
```

默认读取 experiences/java 和 experiences/cpp 中已生成的正负经验。模型服务及重试可能使新结果有差异。预处理只使用变更片段和指定的 harness，未包含完整构建环境。可选运行 python preprocess_cases.py 和 python select_inputs.py 从仓库 Dataset/Dataset-v9/cases 重建到 rebuilt_inputs。为复用原选择策略，筛选预算中预留 15975 token，此数值不是 DeepSeek 的实际请求用量。

## 可选的经验生成步骤

如需重新生成，另行获取上游 Java train 目录，设置 OPENAI_API_KEY 与 SMARTBRAIN_API_KEY 相同，OPENAI_API_BASE 为 https://api.360.cn/v1。以下为单次提取入口，原实验分批提取并补齐至 21172 条后聚类，需核对完整性再继续。第二阶段使用本地 all-MiniLM-L6-v2，首次运行需下载权重。

```sh
python extract_raw_experiences.py /path/to/train raw.csv --model deepseek/deepseek-v4.1-flash
python stage2_resumable.py raw.csv regenerated --llm-model deepseek/deepseek-v4.1-flash
python transfer_experiences.py
python recover_transfer.py
```

迁移默认读取已归档的 experiences/java。若要使用 regenerated，先在独立副本中用新文件替换 experiences/java 下两个 CSV。整条迁移如遇截断，运行 recover_transfer.py 复用已有记录并分段处理剩余条目，输出在 runs/c_transferred。迁移提示词在 transfer_experiences.py 的 SYSTEM_PROMPT，预测提示词见 run_identification.py 与 stage3_answer_first.py。使用新经验评测时在新副本中将对应 CSV 放入 experiences/cpp 并使用空的 runs 预测目录。不要混用不同实验的缓存。
