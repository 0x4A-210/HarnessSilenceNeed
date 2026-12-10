# MAST Baseline 变体说明

本目录是 MAST（An Exploration of Agentic Information Fusion for Test Maintenance Prediction, ASE 2026）
在 C/C++ fuzz harness 场景下的一个固定实验变体，即：

> **最小改动 prompt + C/C++ harness 版 + 不压缩不截取（nocomp/noclip）**

来源：本地 `_official_clone_nocomp_javaalign`（2026-12-07 生成，基于 Dec-01 老代码）。

## 变体组成

| 维度 | 本目录取值 |
| --- | --- |
| 语言 / 数据 | C/C++ fuzz harness，Dataset-v9（48 条：正 24 / 负 24） |
| Prompt | `prompts_c/`：在官方 Java prompts 基础上做**最小措辞改动**（javaalign），`prompts/` 为未改动的 Java 原版 |
| diff 处理 | **不压缩、不截取**：`run_dataset_v9.py` 无 `_compress_hunk`，`agents.py` 无 `_clip_text`，hunk 全文进入 prompt |
| 流水线 | 三路分析（语义 RAG / 词法 BM25 / 静态调用图）→ LLM fusion → post-check |
| 运行参数 | `MAST_LANG=c`，`--max-tests 8 --max-rows 6 --resume` |

## 运行入口

- `run_nocomp_javaalign.sh`：qwen-max / qwen3-coder-flash 等模型，caps 8/6。
- `run_gpt62sol_javaalign.sh`：GPT-6.2-sol，经 360 网关直连 API（非 Codex CLI）。

两者都从 `.env.teacher.local` 读取 `TEACHER_BASE_URL` / `TEACHER_MODEL` / `TEACHER_API_KEY`，
Embedding 使用 `DASHSCOPE_API_KEY`（`text-embedding-v3`）。脚本中的 `PY` 为本地
venv 路径，复现时按环境修改。

## 未纳入本目录的生成物

以下目录/文件是运行产物或缓存，未提交：

- `RAG_Embeddings/`、`dataset_results/`、`logs/`、`Test_Summaries/`（运行时重建）
- `static_analysis/call_graph_*.json`、`lexical_analysis/bm25_index_*/`（按 commit 构建的缓存）
- `.env.local`、`.env.teacher.local`（本地密钥）
