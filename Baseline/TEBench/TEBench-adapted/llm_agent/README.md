# TEBench-adapted / `llm_agent`（纯静态 LLM/Agent 判定基线）

本目录在 `Baseline/TEBench/TEBench-adapted/` 既有的**纯 diff + clang AST 启发式路线**基础上，补全了 **TEBench 风格 LLM/Agent 自主静态更新必要性判定**迁移到本项目 C/C++ fuzz harness 数据集（`Dataset-v10` / `Dataset-v9`）的评测脚本、单元测试与 `Dataset-v9` 参考结果。

## 目录结构

```text
llm_agent/
├── eval_tebench_llm.py          # 主评测脚本（纯 Python 3.10+ 标准库，无第三方 pip 依赖）
├── test_eval_tebench_llm.py     # unittest 单元测试（隔离防泄露、数据加载、解析、指标聚合）
├── .gitignore                   # 忽略 runs/、work/、缓存与临时文件
├── README.md                    # 本说明文件
└── results/
    ├── v9-tebench-gpt6/         # Dataset-v9 48 条结果（codex-ccmax/gpt-6-sol）
    │   ├── results.json
    │   └── summary.md
    └── v9-tebench-gpt62/        # Dataset-v9 48 条结果（codex-ccmax/gpt-6.2-sol）
        ├── results.json
        └── summary.md
```

## 设计与约束

- **严格零标签泄露**：每条样本运行前会导出到独立的临时沙箱目录，且**仅允许复制** `case.json` 与 `input/`；脚本显式禁止并断言沙箱中不存在 `label.json`、`meta.json`、`NOTES.md` 与 `verification/`。
- **纯静态只读约束**：沿用 TEBench `breaking / stale / missing / none` 分类视角生成 `.tebench/TASK.md`，明确禁止编译、配置或运行任何构建脚本、测试程序或 fuzzer，且禁止修改 `input/` 与 `case.json`。
- **兼容两种数据集目录布局**：
  - `Dataset-v10`（含 `dataset.json` 清单）：默认优先读取 `Dataset/Dataset-v10/dataset`。
  - `Dataset-v9`（无 `dataset.json`，直接扫描 `cases/**/case.json` 与同级 `label.json`）。
  - 同时支持 `--git-repo` + `--dataset-rel` + `--git-ref` 通过 `git archive` 直接从指定分支/提交无工作区导出运行。
- **跨平台**：仅使用 Python 标准库（Windows 下使用 `taskkill /T /F` 与 `\\?\` 长路径，POSIX 下使用进程组 `killpg`）。

## 运行前提

- Python **3.10+**（无需额外 `pip install`）
- 已安装并配置好模型凭证的 [`opencode`](https://opencode.ai) CLI（凭证通过你本地的 `opencode` 配置或环境变量注入，本脚本不包含任何硬编码渠道或密钥）

## 常用命令示例

在仓库根目录执行：

```bash
# 1. 运行单元测试
python -m unittest discover -s Baseline/TEBench/TEBench-adapted/llm_agent -v

# 2. 干跑检查 Dataset-v10（不调用 opencode）
python Baseline/TEBench/TEBench-adapted/llm_agent/eval_tebench_llm.py \
  --dataset-dir Dataset/Dataset-v10/dataset \
  --dry-run --limit 5

# 3. 在 Dataset-v10 上正式评测（支持 --ids 抽样、--resume 断点续跑）
python Baseline/TEBench/TEBench-adapted/llm_agent/eval_tebench_llm.py \
  --dataset-dir Dataset/Dataset-v10/dataset \
  --model deepseek/deepseek-v4-pro \
  --run-id v10-tebench-ds \
  --workers 3 --timeout 300 --resume

# 4. 在 Dataset-v9（无 dataset.json 布局）上评测
python Baseline/TEBench/TEBench-adapted/llm_agent/eval_tebench_llm.py \
  --dataset-dir Dataset/Dataset-v9 \
  --model codex-ccmax/gpt-6-sol \
  --run-id v9-tebench-gpt6

# 5. 直接从 git 提交读取（适用于稀疏克隆或指定历史 commit）
python Baseline/TEBench/TEBench-adapted/llm_agent/eval_tebench_llm.py \
  --git-repo . \
  --dataset-rel Dataset/Dataset-v10/dataset \
  --git-ref HEAD \
  --dry-run --limit 5
```

可选参数说明：
- `--opencode-bin`：自定义 `opencode` 可执行文件路径。
- `--unset-proxy`：调用直连 API 网关时，为 `opencode` 子进程清空 `HTTP(S)_PROXY` / `ALL_PROXY`。
- `--extra-arg`：透传额外参数给 `opencode run`（可重复指定）。

## Dataset-v9（48 条）已完成结果概览

| 模型（均完成 48/48） | Acc (%) | 阳 P (%) | 阳 R (%) | 阳 F1 (%) | 阴 P (%) | 阴 R (%) | 阴 F1 (%) | FPR (%) | FNR (%) | `introduced` 召回 | `preexisting` 召回 | 均耗时 (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `deepseek/deepseek-v4-pro` | 68.8 | 90.9 | 41.7 | 57.1 | 62.2 | 95.8 | 75.4 | 4.2 | 58.3 | 83.3% (10/12) | 0.0% (0/12) | 56.9 |
| `codex-ccmax/gpt-6-sol` | **70.8** | 81.2 | 54.2 | **65.0** | 65.6 | 87.5 | 75.0 | 12.5 | 45.8 | 91.7% (11/12) | 16.7% (2/12) | 240.0 |
| `codex-ccmax/gpt-6.2-sol` | 66.7 | 70.0 | 58.3 | 63.6 | 64.3 | 75.0 | 69.2 | 25.0 | 41.7 | 100.0% (12/12) | 16.7% (2/12) | 223.6 |

- `results/` 下已随附 `codex-ccmax/gpt-6-sol` 与 `codex-ccmax/gpt-6.2-sol` 的脱敏 `results.json` 与 `summary.md`（移除了本地自定义渠道前缀）。
- `deepseek/deepseek-v4-pro` 为早期本地运行汇总数据，未单独保留原始 `results.json`，故仅在上表中列出核心指标对照。
