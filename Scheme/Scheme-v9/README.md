# scheme-v9：静态的 fuzz harness 维护需求检测

> 2026-12-17 更新

给定库变更的 diff、变更后的源码和旧 fuzz harness，Scheme-v9 静态判断该 harness 现在是否需要维护。只要缺口在当前源码上成立，即使此前已经存在，也可以触发告警。

默认流程为静态证据提取、候选缺口发现、必要性复核和范围判定。按需补读证据并核验引用。常规样本只需发现和复核两轮。证据分段、补读、新候选复核、引用修复和输出纠正可能增加调用次数。

`prediction.json` 中的 `maintenance_verdict` 和 `verdict` 取值相同。只有 `needs_update` 会令 `maintenance_alarm` 为真。`satisfied_in_scope` 表示范围内已确认满足要求，`unknown` 表示未决。默认关闭的 `cascade_force_binary` 可对未决样本追加一次二分类。

本版移除了时间归因。级联和逐义务引擎都不再重建前版本，也不再输出 `attribution_status`、`introduced_by_this_change` 或 `joint_*`。评测只使用维护结论，按阳性或阴性、显式或隐式分组。结果在运行目录的 `evaluation/{rows,metrics,matrix}.json`，旧格式的冻结预测也可读取。历史报告中的时间指标和成本仅适用于原运行。

本目录可以独立运行，不依赖其他工程目录。

## 文档

| 文档 | 内容 |
|---|---|
| [方案说明.md](方案说明.md) | **方案的完整说明**：目标、规格、流程、程序侧保证、模型后端、实验结果、局限和下一步 |
| [context.md](context.md) | 代码组织、数据流、模块职责 |
| [docs/判定规格.md](docs/判定规格.md) | 判定条款 D1–D9 / J1–J6 / E1–E4，提示词的唯一来源 |
| [docs/规则审计.md](docs/规则审计.md) | v7 提示词的逐句审计，以及之后每次规格修订的依据 |
| [docs/运行状态.md](docs/运行状态.md) | 每次全量运行和单样本重测的结果与分析 |
| [docs/级联流程与模型后端.md](docs/级联流程与模型后端.md) | 级联流程与模型后端的设计、会话 / 缓存验证记录 |
| `reports/<run>.md` | 各次全量运行的评测报告 |

## 继承自 v8 的结果（开发集 Dataset-v8 共 48 条，Codex `gpt-6-sol`，high，两次全量的平均）

| 准确率 | 精确率 | 召回率 | F1 | 误报率 | 漏报率 | 综合严格准确率 | 单条平均耗时 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 82.3% | 84.5% | 79.2% | 81.7% | 14.6% | 20.8% | 80.2% | 371 秒 |

这些都是**开发集**上的结果：多处规格修订是在看过开发集的错误之后做的，结论需要在独立测试集上验证。详见 `方案说明.md` 第 8、11 节。

这张表是 **v8 用 CLI 后端测得的**，v9 换了传输方式后尚未重新全量测量；在 v9 上跑出结果之前，不要把它当作 v9 的指标。

## 环境与运行

推荐使用 Python 3.11 及以上。模型调用走 **API key + 官方 SDK**（`anthropic` / `openai`），不依赖任何本机 CLI。

凭据从环境变量读取，仓库里不存任何密钥：

```bash
export ANTHROPIC_API_KEY=...        # 或 ANTHROPIC_AUTH_TOKEN
export ANTHROPIC_BASE_URL=...       # 可选，指向兼容网关
export OPENAI_API_KEY=...
export OPENAI_BASE_URL=...           # 可选
```

也可以在配置里用 `llm.api_key_env` 指定别的环境变量名、用 `llm.base_url` 写死网关地址。

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-lock.txt
.venv/bin/pip install --no-build-isolation -e .
.venv/bin/python -m pytest -q                         # 离线测试，不调用模型

# 单条样本（默认：级联流程 + OpenAI 协议后端）
.venv/bin/python -m scheme_v9 analyze --input workspace/inputs/<case> --output workspace/single/<name>
# 换用 Anthropic 协议后端，或逐义务复核流程
.venv/bin/python -m scheme_v9 --config configs/anthropic.yaml analyze --input ... --output ...
.venv/bin/python -m scheme_v9 --config configs/legacy-dual.yaml analyze --input ... --output ...

# 全量运行（运行目录名必须是新的）与评测（这时才读标签）
.venv/bin/python -m scheme_v9 batch --run <run-name>
.venv/bin/python -m scheme_v9 evaluate --run <run-name>   # 报告写到 reports/<run-name>.md
.venv/bin/python -m scheme_v9 verify --run <run-name>     # 核验输入和冻结产物的哈希
```

- 批量运行的样本数量，由 `workspace/inputs/case-*/manifest.json` 自动发现。
- 账户额度耗尽时，批量运行会停止，并写入 `incomplete.json`，这次运行不会被冻结。
- 被安全过滤拦截的样本单独记为 `ContentFlagged`，结果为 `unknown`。
- 配置可以用 `extends:` 继承，只写需要覆盖的部分，例如 `configs/anthropic.yaml`。

## 数据

- `workspace/inputs/case-*`：Dataset-v8 中 48 条样本准备好的输入（`case.json`、`manifest.json`、`input/{change.diff, source/, harness/}`），样本 ID 为中性编号。
- `workspace/private/`：标签和样本映射，只有评测时才读取。
- `workspace/runs/<run>/`：每次全量运行的预测、逐轮原始记录（提示词、schema、事件流、用量）和冻结清单。

## 目录结构

```text
scheme-v9/
├── README.md                        # 本文件
├── 方案说明.md                      # 方案的完整说明
├── context.md                       # 代码组织与数据流
├── pyproject.toml / requirements-lock.txt / .gitignore
├── configs/
│   ├── default.yaml                 # 默认：级联流程 + openai_api（gpt-6-sol，high）+ program_facts
│   ├── anthropic.yaml               # 换用 anthropic SDK（只覆盖 provider / model / effort）
│   └── legacy-dual.yaml             # 逐义务复核引擎（兼容旧配置名）
├── docs/
│   ├── 判定规格.md                   # 判定条款（提示词的唯一来源）
│   ├── 规则审计.md                   # 规则审计与修订记录
│   ├── 运行状态.md                   # 运行与重测的结果
│   └── 级联流程与模型后端.md          # 流程与后端的设计、验证记录
├── src/scheme_v9/
│   ├── __main__.py / cli.py         # 命令入口：analyze / batch / evaluate / verify
│   ├── engine.py                    # 按配置选择引擎
│   ├── runner.py                    # 批量运行、技术重试、额度停止、冻结
│   ├── budget.py / models.py / source_text.py / util.py
│   ├── analysis/                    # changes.py（diff 解析）、syntax.py（Tree-sitter）
│   ├── context/                     # reader.py（白名单与哈希）、search.py（符号搜索）、cache.py
│   ├── evaluation/                  # metrics.py、dimensions.py、report.py
│   └── llm/
│       ├── backends.py              # 模型后端：anthropic / openai SDK、续接 / 分叉、故障分类
│       ├── build_facts.py           # 构建配置事实（A 编译期配置、B 构建路径）
│       ├── evidence_locations.py    # 引用定位与内容哈希核验
│       ├── whole_functions.py / controlled_reader.py / diff_pages.py / catalog.py / context.py
│       ├── obligation_packets.py / obligation_ledger.py
│       ├── schema.py / verify.py
│       └── attribution/
│           ├── spec.py              # 规格条款 → 提示词
│           ├── cascade.py           # ★ 级联会话引擎
│           ├── policy.py / necessity_proof.py / necessity.py
│           ├── maintenance.py / scope.py
│           ├── retrieval.py / build_context.py / callers.py / missing_context.py
│           ├── symbols.py / paths.py / target_contract.py
│           └── pipeline.py / head.py  # 逐义务复核引擎
├── tests/                           # 离线测试（test_cascade.py、test_build_facts.py、test_spec_prompts.py 等）
├── tools/
│   ├── verify_sessions.py           # 会话续接与缓存验证
│   └── verify_nullable.py           # “对象或 null” schema 的兼容性验证
├── reports/
│   ├── task1-spec.md … task4-b.md   # 各次全量运行的评测报告
│   └── verification/                # 后端验证的原始记录
└── workspace/
    ├── inputs/                      # 48 条准备好的输入（约 1.3 GB）
    ├── private/                     # 标签与映射（只在评测时读取）
    ├── dataset_manifest.json / preparation.json
    ├── runs/                        # task1-spec、task2-cascade-codex、task3-facts-timing-codex、task4-a、task4-b
    └── single/                      # 单样本调试与重测记录
```
