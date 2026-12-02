# SixTypeDataset Positive-24 — 2026-11-30 ~ 12-06

24 条 OSS-Fuzz 真实阳性样本，四个象限各 6 条；每个象限各覆盖 api / configuration / input_format / state / lifecycle / mix 各 1 条：

- 显式 / 本次（explicit, introduced_by_this_change=true）6 条
- 显式 / 非本次（explicit, introduced_by_this_change=false）6 条
- 隐式 / 本次（silent, introduced_by_this_change=true）6 条
- 隐式 / 非本次（silent, introduced_by_this_change=false）6 条

目录名沿用 ToyDataset 的 `<ID>_<project>_<M 前 10 位>` 约定；每条都包含 `input/source/` 的完整 `lib(M)` 源码树、`input/harness/oss-fuzz/` 的完整 harness 项目目录、`git diff --full-index M^1 M`，以及 `label.json` / `meta.json` / `case.json` / `NOTES.md` / `verification/`。

## 象限 × 类型矩阵

### 显式 / 本次

| id | type | project | M | H | source files | 复验层级 |
|---|---|---|---|---|---:|---|
| SN-14 | `api` | llamacpp | `7eee341bee` | `7a00481cad` | 988 | B (source-level) |
| SN-15 | `configuration` | glslang | `589431af5c` | `53dcfc70f7` | 2817 | B (source-level) |
| SN-16 | `input_format` | jbig2dec | `27817ffbb6` | `91677ca45b` | 60 | B (source-level) |
| SN-17 | `state` | nginx | `b6b2a45fb6` | `631cb2886a` | 505 | B (source-level) |
| SN-18 | `lifecycle` | libusb | `0e8f3997bd` | `c1b71d9304` | 150 | B (source-level) |
| SN-19 | `mix` | njs | `ef08c95850` | `c58e524b8d` | 168 | B (source-level) |

### 显式 / 非本次

| id | type | project | M | H | source files | 复验层级 |
|---|---|---|---|---|---:|---|
| SN-04 | `api` | uriparser | `7e26c3e6c3` | `bdb0b339d0` | 65 | B (source-level) |
| SN-05 | `configuration` | njs | `d594d5f841` | `6f7dfda609` | 170 | B (source-level) |
| SN-06 | `input_format` | lzo | `0083878c23` | `9503ea34f5` | 306 | B (source-level) |
| SN-07 | `state` | jbig2dec | `7e45faa81d` | `8faac99098` | 61 | B (source-level) |
| SN-08 | `lifecycle` | tidy-html5 | `d08ddc2860` | `39580d0b77` | 1607 | B (source-level) |
| SN-09 | `mix` | bzip2 | `66c46b8c94` | `745471a8a3` | 78 | B (source-level) |

### 隐式 / 本次

| id | type | project | M | H | source files | 复验层级 |
|---|---|---|---|---|---:|---|
| SN-03 | `api` | spdlog | `147bf04d08` | `016072db68` | 127 | A (gcov) |
| SN-20 | `configuration` | nlohmann-json | `89c98dfc20` | — | 944 | B (source-level) |
| SN-21 | `input_format` | opus | `5809b1a9a2` | `518aaf109a` | 723 | B (source-level) |
| SN-22 | `state` | json-c | `7662139501` | — | 205 | B (source-level) |
| SN-23 | `lifecycle` | cairo | `4c1987b0f0` | — | 4924 | B (source-level) |
| SN-24 | `mix` | libspng | `72cc7f1888` | — | 263 | B (source-level) |

### 隐式 / 非本次

| id | type | project | M | H | source files | 复验层级 |
|---|---|---|---|---|---:|---|
| SN-01 | `input_format` | quickjs | `3b45d155c7` | `f0dd7af07f` | 65 | A (gcov) |
| SN-02 | `state` | giflib | `ee776f920f` | `c205defe5f` | 129 | A (gcov) |
| SN-10 | `api` | libexif | `cf37dc7934` | `1e9cae0bdf` | 182 | B (source-level) |
| SN-11 | `configuration` | libraw | `fde7ad289c` | `e3aaf609aa` | 202 | B (source-level) |
| SN-12 | `lifecycle` | cairo | `1adaf1e7c5` | `e946b5e412` | 4935 | B (source-level) |
| SN-13 | `mix` | libraw | `8382fac2d0` | `5f4bb59dc6` | 213 | B (source-level) |

## 复验层级

- **A（gcov 实测）**：SN-01 quickjs、SN-02 giflib、SN-03 spdlog 用 gcc/g++ 13.3 + gcov 在 lib(M)/lib(M^1) 上实测了旧/新 harness 的命中差异（quickjs 的 JS_Eval 路径 0→5 次；giflib 的 dgif_lib.c 未执行行 503→290，M^1 上 501；spdlog backtracer ctor/add 0→3/84396）。
- **B（source-level + 真实提交）**：其余 21 条按 OSS-Fuzz H 提交的 diff/标题、上游 M 的实际代码改动、以及 H^1 harness 的调用点逐项核对。`verification.experiments.json` 的 `budget_note` 明确标注 “source-level”，不冒充完整构建。

## 判定口径

- `positive`：harness 需要更新。
- `explicit`：不改 harness 就编译/链接失败或运行即崩溃/报错；`silent`：照常编译运行，但目标代码测不到。
- `introduced_by_this_change=true`：M^1 上旧 harness 仍可用，是 M 引入/暴露的缺口；`false`：缺口在 M^1 已存在，M 只是被检查的这次变更。
- 类型：`api`（函数/返回值语义）、`configuration`（构建配置、编译宏、运行期选项）、`input_format`（可接受的输入格式/尺寸）、`state`（跨调用状态/复用与重置）、`lifecycle`（初始化/销毁/所有权/调用顺序）、`mix`（多个维度且每个都必须修）。

## 完整性与去重

- `input/source/` 均为提交 M 时刻的完整源码树（`verification/source_blobs.json` 覆盖全部文件；`meta.source_file_count` 与之一致）。已用上游 M 的 git tree 逐文件核对：24 条的文件集合与 blob 内容（按 CRLF/LF 归一化）全部一致。仅有以下平台性物化差异：符号链接被展开为目标文件内容（SN-14 `spm-headers/*.h`、SN-18 `README`），SN-14 的子模块 `ggml/src/kompute` 保留 `.gitmodules` 与 gitlink 指针但未展开子模块内容。
- `input/harness/oss-fuzz/` 均为 H^1（或标注的 harness 修订）的完整 OSS-Fuzz 项目目录，已与 `projects/<name>` 在声明的 `oss_rev` 上逐文件核对一致（SN-22 json-c 按 `156f862e59`、SN-23 cairo 按 `bd4572dda9`）；对于 fuzzer 位于上游仓库的项目（nlohmann-json、opus、json-c、libspng），已把对应 in-tree fuzzer 一并放入 `input/harness/oss-fuzz/intree/` 并在 NOTES 中说明。
- `input/change.diff` 均为 `git diff --full-index M^1 M`；新旧两侧 blob 哈希已分别对上游 M/M^1 全量核对（SN-11 已改用真实第一父提交重新生成）。
- 与 HarnessSilenceNeed 各分支（Dataset-v9/v10/wz/wsy/hhy）比对：没有相同 M、没有相同 H、没有相同 patch_id。
- 项目层面 nlohmann-json、libspng 与 v9 同项目，json-c 与 v9/v10 同项目（v10 亦有一条 json-c state，但 M/patch_id 不同），但 M/H/patch_id 均不同；cairo 仅在本数据集出现（SN-12/SN-23 不同 M）；其余项目未在之前数据集中出现。

## 已知限制（如实说明）

- SN-16（jbig2dec / explicit / introduced / input_format）的 introduced 归因基于 M 对 Memento 分配跟踪的整体重写；H 侧（缺少 jbig2_ctx_new 判空）是确凿的。若要求“引入提交”必须是单点 API 变更，这条应在后续轮次替换。
- SN-17（nginx / explicit / introduced / state）与 SN-18（libusb / explicit / introduced / lifecycle）依据 M 的状态/布局变更与 H 的适配 diff 做 source-level 归因，未做全量 nginx/libusb 构建。
- SN-20/21/22/23/24 的 silent 缺口是结构性的（新选项/新格式/新状态/reset/销毁清理路径没有调用点），gap 行号是代码锚点，不是 libFuzzer 长时间运行的命中统计。其中 SN-22（json-c `high_surrogate` reset）与 SN-23（cairo 销毁期字体选项清理）为 `counterfactual_fix`（无真实 OSS-Fuzz H），证据为 source-level。
- SN-02 的 `gap.lines` 采用区间写法（`文件:起-止`），其余样本为逐行 `文件:行号`；下游解析需同时兼容两种。

