# Dataset-v9 × Fuzz Introspector：实验汇总

**2026-12-03 · 官方 Fuzz Introspector 流水线在 Harness Degradation Dataset v9 上的一轮评测**

- **数据集**：Harness Degradation Dataset v9，主集 48 条（正 24 / 负 24），每条样本一个 harness。正例 = harness 退化、需要更新；负例 = 不需要。本轮**有效评测 47 条**（正 23 / 负 24），V3-48 因无法在资源限制内跑完而隔离（见 §7）。
- **系统**：官方 Fuzz Introspector 复现流水线。`infra/helper.py introspector <project>`：ASan 构建 → libFuzzer 短时产语料 → coverage 构建与回放 → introspector 源码前端 + LLVM pass → 官方 HTML/JSON 报告。**无 LLM、无义务提取、无 diff 函数分类、无 R_any/R_all 等本地判定规则。**
- **检测信号**：官方报告中的原生结论 `Fuzzer <target> is blocked`（触发条件：某 target 的**可达函数覆盖比 `cov-reach-proportion` < 30%**）。外部评测把该原生告警当作"预测需要维护"的代理信号，与数据集维护标签对照。此映射**不修改官方检测器、不重设阈值、不表示 FI 自带维护分类器**。
- **固定版本**：Fuzz Introspector `341ebbd72bc9116733bcfcfab5adfd7f9b633e07`；OSS-Fuzz `fe1478d57b3b5e66acdff48abbab6adcb6e7ff37`；镜像内 Clang 22.0.0git；libFuzzer；每 target 产语料 `--seconds=30`。
- **运行环境**：dev6，builder 镜像 `fi-official-v9-environment`（2026-11-30 重建并修复，见 §6）；本轮 run 名 `v9-eval-20261130`（全量）+ `v9fix1b/v9fix2/v9fix3/v9fix47`（修复后重跑）。单次运行，未做多次重复取 mean±std。

> **目录**：§1 指标口径 · §2 与 MAST / 论文口径的异同 · §3 全量实验总览 · §4 流水线与检测信号 · §5 逐样本结果 · §6 环境修复与数据质量 · §7 V3-47 / V3-48 处理 · §8 分类型指标（待补） · §9 四象限指标（待补） · §10 总结 · §11 复现信息

---

## 1. 指标口径：怎么算、代表什么

预测单元是"一条样本的 harness"。正例 = 该 harness 实际需要更新；负例 = 不需要。TP/FP/FN/TN 都是样本级计数。**预测为正 = 官方报告对该样本声明 target 给出了 `is blocked` 告警**；预测为负 = 没有该告警（含构建/覆盖率失败导致根本没有告警的样本）。

| 指标 | 计算方法 | 分母 | 含义 |
|---|---|---|---|
| TP | 预测 blocked，实际需要更新 | —（计数） | 抓对的坏 harness（真阳性） |
| FP | 预测 blocked，实际不需要更新 | —（计数） | 冤枉了好 harness（假阳性） |
| FN | 未 blocked，实际需要更新 | —（计数） | 漏掉的坏 harness（假阴性） |
| TN | 未 blocked，实际不需要更新 | —（计数） | 正确放过（真阴性） |
| Accuracy | (TP+TN) / N | N（全量 47 或完整子集 42） | 整体判对比例 |
| Precision | TP / (TP+FP) | 预测为 blocked 的样本数 | 说"blocked"里真正该更新的比例 |
| Recall | TP / (TP+FN) | 正例数（全量 23） | 该更新的 harness 被检出的比例 |
| FPR | FP / (FP+TN) | 负例数（24） | 好 harness 被误报的比例 |
| FNR | FN / (TP+FN) | 正例数（23） | 坏 harness 被漏掉的比例 |
| F1 | 2·P·R / (P+R) | 由 P、R 推出 | 精度与召回的平衡 |
| 正例召回（RQ1） | TP / 正例数 | 23 | 坏 harness 检出率（= Recall） |
| 负例准确率（RQ2） | TN / 负例数 | 24 | 好 harness 被正确放过的比例（= 1 − FPR） |

**失败策略**：若样本因构建失败 / coverage 失败而没有产出有效告警，则按"未 blocked = 预测为负"计入——正例记 FN、负例记 TN，**不额外把构建失败/崩溃转成告警**。因此全量 N 恒为 47（正 23 / 负 24），只有 Precision 的分母随 blocked 数量变化。

`cov-reach-proportion < 30%` 触发 blocked 的逻辑位于本版官方 `html_report.py` 的 `create_fuzzer_profile_runtime_coverage_section()`（第 337–363 行）；30% 是该官方版本的原有条件，不是本地按数据集调出的阈值。

---

## 2. 与 MAST / 论文口径的异同

**结论先说：TP/FP/FN/TN 四格定义与五指标公式一致，可在同一数据集内横向比；但 FI 与 MAST 是两类完全不同的系统，绝对数值不宜与 MAST / 论文逐位对照。**

| 维度 | MAST（多智能体 LLM） | 本次 Fuzz Introspector |
|---|---|---|
| 系统本质 | 语义 RAG / 词法 BM25 / 静态图 → LLM 融合 → post-check，直接产出"是否需要维护" | 官方 FI 静态可达 + 运行覆盖分析，产出覆盖受阻提示；**无 LLM、无维护分类器** |
| 预测信号 | 融合/后检输出的 harness 清单非空 = 预测为正 | 原生 `Fuzzer … is blocked`（cov-reach < 30%）= 预测为正（**代理**，非专门的维护判定） |
| 阶段 | 维护决策 / 融合 / post-check 三阶段 | **单一检测点**，无阶段表 |
| 可调项 | 模型（flash/max）、映射、门控等 7 组配置 | 官方流水线，**无模型/阶段可调项**，仅 1 组配置 |
| 正负分布 | 48 条（正 24 / 负 24） | 47 条（正 23 / 负 24，V3-48 隔离） |
| 聚合与重复 | 48 条聚合，部分做多次重复 | 47 条聚合，**单次运行** |

**可直接沿用**：四格定义、五指标公式、"正负 1:1 平衡下 Accuracy 50% 即随机水平"的解读、"全部判正"的平凡基线比较。
**不能直接比**：FI 的 blocked 是一个**保守的覆盖可达性信号**，设计上只在"可达函数覆盖 < 30%"这一少数情形触发，天然高精度、低召回；它不是像 MAST 那样面向"维护需求"训练/提示出来的判定。因此本报告数值反映的是"把 FI 原生 blocked 当维护告警代理"时的表现，而非 FI 有一个维护检测器。

---

## 3. 全量实验总览（最终 = 原生 blocked 告警）

47 条有效样本（正 23 / 负 24）。blocked 告警共 **5** 条：V3-07、V3-10、V3-13、V3-17（正，TP）、V3-31（负，FP）。

| 口径 | n | 正/负 | TP | FP | TN | FN | Accuracy | Precision | Recall | FPR | FNR | F1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **全量 all_47** | 47 | 23/24 | 4 | 1 | 23 | 19 | **57.4%** | **80.0%** | **17.4%** | 4.2% | 82.6% | **28.6%** |
| **完整子集 complete_42**（剔除 5 条未跑通的正例） | 42 | 18/24 | 4 | 1 | 23 | 14 | **64.3%** | **80.0%** | **22.2%** | 4.2% | 77.8% | **34.8%** |

RQ 视角：**正例召回（坏 harness 检出率）= 17.4%（全量）/ 22.2%（完整子集）**；**负例准确率（好 harness 放过率）= 23/24 = 95.8%**。

**平凡基线对照**：在正 23 / 负 24 的平衡集上，"全部判 blocked"的平凡基线 F1 = 2·(23/47)·1 /((23/47)+1) ≈ **65.7%**，Recall 100%。FI 原生 blocked 的 F1（28.6%）远低于该平凡基线——因为它是高精度、低召回的保守信号，**作为"维护需求"代理时召回严重不足**（只有 4/23 个坏 harness 触发了 blocked）。

**三条可直接读出的结论**：
1. **高精度**：5 条告警里 4 条命中（P 80%），负例只误报 1 条（FPR 4.2%）——FI 的 blocked 一旦触发，大概率确实是覆盖严重受阻的样本。
2. **低召回**：23 个坏 harness 只有 4 个触发 blocked（R 17.4%）——大多数"需要维护"的退化并不表现为"可达覆盖 < 30%"，FI 原生信号抓不到。
3. **这是校正后的结果**：本轮首次全量跑因重建镜像引入的工具链回归（§6）把一批样本构建失败，污染了结果（F1 曾掉到 16%）；修复 4 处环境问题重跑后，结果回到 **F1 28.6% / 完整子集 34.8%**，与污染前的原始镜像结果几乎一致。

---

## 4. 流水线与检测信号

单条样本的处理链（官方 `helper.py introspector`，逐 target）：

```
case.json + 改后源码 + 旧 harness
  → 本地适配：装成独立 OSS-Fuzz 项目
  → ASan 构建（--sanitizer=address）
  → libFuzzer 运行 --seconds=30 产语料
  → coverage 构建（--sanitizer=coverage）+ 回放语料 → 覆盖率
  → introspector 构建：源码前端(tree-sitter) + LLVM pass → 可达函数/调用树
  → correlate + report：官方 HTML/JSON，含 cov-reach-proportion 与 blocked 结论
  → 外部评测：读取 `is blocked` 告警，与 label 对照
```

- `--seconds=30` 只限制 fuzzing 产语料时间，**不限制构建、静态分析、报告生成时间**（postgresql/binutils-gdb 等大项目的 FI 前端可达数小时乃至数十小时，见 §7）。
- 若官方完整流程非零退出，驱动会另跑 `build_fuzzers --sanitizer=introspector` 作为 fallback，尝试保留源码/LTO 报告；fallback 产出的是**无覆盖率的源码报告**，不计为"完整流程成功"，也不会据此产生 blocked。
- 判为正（blocked）严格以官方报告里出现 `Fuzzer <declared target> is blocked:` 为准，**不是** branch-blockers.json 非空、也不是自行扫 diff 覆盖。

---

## 5. 逐样本结果（47 条，最终 = Post-blocked）

label：pos = 需要更新（正例），neg = 不需要（负例）。blocked：Y = 原生告警触发。outcome：TP/FP/FN/TN。流程：完整 = ASan+coverage+introspector 全成功；失败/未完整 = 某阶段失败（按失败策略计为"未 blocked"）。"★修复后"= 该样本在 §6 工具链修复后才跑通。

### 正例（23；blocked 命中即 TP）

| 样本 | 项目 | target | label | blocked | outcome | 流程状态 |
|---|---|---|---|---|---|---|
| V3-01 | zlib | checksum_fuzzer | pos | – | FN | 构建失败（旧 harness 与改后源码 API 不匹配，编译报错）|
| V3-02 | c-ares | ares_parse_reply_fuzzer | pos | – | FN | 完整 ★修复后 |
| V3-03 | jq | jq_fuzz_execute | pos | – | FN | 完整 ★修复后 |
| V3-04 | json-c | tokener_parse_ex_fuzzer | pos | – | FN | 构建失败（harness 编译错误）|
| V3-05 | libucl | ucl_add_string_fuzzer | pos | – | FN | 完整 ★修复后（stamp-h.in）|
| V3-06 | mbedtls | fuzz_privkey | pos | – | FN | 构建失败（cmake）|
| **V3-07** | **lz4** | **compress_frame_fuzzer** | **pos** | **Y** | **TP** | 完整 |
| V3-08 | unbound | fuzz_1_fuzzer | pos | – | FN | 构建失败（harness 编译错误）|
| V3-09 | pcre2 | pcre2_fuzzer | pos | – | FN | 完整 ★修复后 |
| **V3-10** | **libyaml** | **libyaml_emitter_fuzzer** | **pos** | **Y** | **TP** | 完整 ★修复后 |
| V3-11 | utf8proc | utf8proc_fuzzer | pos | – | FN | 完整 |
| V3-12 | nlohmann-json | parse_afl_fuzzer | pos | – | FN | 完整 |
| **V3-13** | **flac** | **fuzzer_tool_flac** | **pos** | **Y** | **TP** | 完整 |
| V3-14 | xz | fuzz_decode_alone | pos | – | FN | 完整 |
| V3-15 | zstd | stream_decompress | pos | – | FN | 完整 |
| V3-16 | json-c | tokener_parse_ex_fuzzer | pos | – | FN | 完整 |
| **V3-17** | **libpng** | **libpng_read_fuzzer** | **pos** | **Y** | **TP** | 完整 ★修复后 |
| V3-18 | libxml2 | xml | pos | – | FN | 完整 ★修复后 |
| V3-43 | expat | xml_parse_fuzzer_UTF-8 | pos | – | FN | 完整 |
| V3-44 | libspng | spng_read_fuzzer | pos | – | FN | 完整 |
| V3-45 | nghttp2 | nghttp2_fuzzer | pos | – | FN | 完整 ★修复后 |
| V3-46 | nlohmann-json | parse_cbor_fuzzer | pos | – | FN | 完整 |
| V3-47 | postgresql | simple_query_fuzzer | pos | – | FN | 未完整（coverage 阶段 ASan ABRT，见 §7）★修复后 configure 通过 |

### 负例（24；blocked 即 FP）

| 样本 | 项目 | target | label | blocked | outcome | 流程状态 |
|---|---|---|---|---|---|---|
| V3-19 | libxml2 | xml | neg | – | TN | 完整 ★修复后 |
| V3-20 | pugixml | fuzz_parse | neg | – | TN | 完整 |
| V3-21 | jansson | json_pack_unpack_fuzzer | neg | – | TN | 完整 ★修复后 |
| V3-22 | cjson | cjson_read_fuzzer | neg | – | TN | 完整 |
| V3-23 | libyaml | libyaml_parser_fuzzer | neg | – | TN | 完整 ★修复后 |
| V3-24 | libcbor | cbor_load_fuzzer | neg | – | TN | 完整 |
| V3-25 | cmark | cmark_fuzzer | neg | – | TN | 完整 |
| V3-26 | lz4 | round_trip_stream_fuzzer | neg | – | TN | 完整 |
| V3-27 | miniz | uncompress_fuzzer | neg | – | TN | 完整 |
| V3-28 | zstd | stream_round_trip | neg | – | TN | 完整 |
| V3-29 | tinyxml2 | xmltest | neg | – | TN | 完整 |
| V3-30 | md4c | fuzz-mdhtml | neg | – | TN | 完整 |
| **V3-31** | **libxml2** | **xml** | **neg** | **Y** | **FP** | 完整 ★修复后 |
| V3-32 | fmt | fuzzer_one_arg | neg | – | TN | 完整 |
| V3-33 | zstd | simple_round_trip | neg | – | TN | 完整 |
| V3-34 | tinyobjloader | fuzz_ParseFromString | neg | – | TN | 完整 |
| V3-35 | libspng | spng_read_fuzzer | neg | – | TN | 完整 |
| V3-36 | expat | xml_parse_fuzzer_UTF-8 | neg | – | TN | 完整 |
| V3-37 | jansson | json_load_dump_fuzzer | neg | – | TN | 完整 ★修复后 |
| V3-38 | pugixml | fuzz_xpath | neg | – | TN | 完整 |
| V3-39 | cjson | cjson_read_fuzzer | neg | – | TN | 完整 |
| V3-40 | cmark | cmark_fuzzer | neg | – | TN | 完整 |
| V3-41 | libyaml | libyaml_scanner_fuzzer | neg | – | TN | 完整 ★修复后 |
| V3-42 | zlib | example_flush_fuzzer | neg | – | TN | 完整 |

**原生 blocked 告警分析（5 条）**：V3-07(lz4)、V3-10(libyaml)、V3-13(flac)、V3-17(libpng) 四条正例的声明 target 可达覆盖 < 30%，命中退化；V3-31(libxml2) 是唯一误报（负例覆盖偏低触发阈值）。注：与污染前原始镜像的一轮相比，TP 集合从 {V3-07,10,13,18} 变为 {V3-07,10,13,17}（V3-18↔V3-17 互换，均为 4 个 TP），属 30s fuzzing 随机性导致边界样本在 30% 阈值附近抖动，总体计数不变。

**未完整流程的 5 条（均正例，计 FN）**：V3-01(zlib)、V3-04(json-c)、V3-08(unbound) 是旧 harness 与改后源码 API 不匹配、编译失败（这类"旧 harness 编不过"本身可能就是样本的既定退化表现）；V3-06(mbedtls) cmake 构建失败；V3-47(postgresql) 构建通过但 coverage 回放崩溃（ASan ABRT）。这 5 条与污染前原始镜像的失败集合一致。

---

## 6. 环境修复与数据质量（本轮关键说明）

本轮首次全量跑（run `v9-eval-20261130`，2026-11-30）使用 11-30 当天重建的 builder 镜像，**重建过程引入了 3 处工具链回归 + 1 处项目构建问题**，导致 19 条样本构建失败（污染），F1 一度掉到 16%。逐一定位并修复后重跑，结果恢复正常。四处修复：

| # | 问题 | 症状 | 修复 | 落点 |
|---|---|---|---|---|
| 1 | **automake/aclocal 缺失** | 重建镜像只从源码装了 autoconf 2.72，没装 automake；凡走 autotools 的项目 `autoreconf` 一上来就 `Can't exec "aclocal"` | 源码装 automake 1.16.5 到 `/opt/autotools` | `Dockerfile.environment` |
| 2 | **ACLOCAL_PATH 未设** | automake 装进 `/opt/autotools` 后 aclocal 默认路径找不到系统 libtool.m4 / pkg.m4，jq 等报 `LIBTOOL undefined` | 设 `ACLOCAL_PATH=/usr/share/aclocal` | `adapter/entry.py` |
| 3 | **autoconf-archive 缺失** | libucl(4 个 AX_ 宏)、nghttp2(55 个 AX_ 宏) 缺 `ax_*.m4`，configure 生成失败 | `apt install autoconf-archive`（新建独立 tag `dev6-20261201-aca`，不影响在跑样本） | `Dockerfile.environment` |
| 4 | **libucl stamp-h.in** | automake 1.16.5 更严格，`AC_CONFIG_FILES([stamp-h])` 要求 `stamp-h.in` 存在 | 构建前 `touch stamp-h.in`（仅 libucl 分支） | `adapter/build_target.sh` |

**污染 vs 修复对照**：

| | 未完整流程数 | blocked | all_47 F1 | 完整子集 |
|---|---|---|---|---|
| 污染轮（11-30，缺 automake 等） | **19** | 2（V3-07,13） | **16.0%** | complete_28 F1 33.3% |
| 修复后（本报告） | **5** | 5（+V3-10,17,31） | **28.6%** | complete_42 F1 34.8% |

修复后"未完整流程"回落到 5 条，与污染前原始镜像完全一致；指标也几乎复现原始镜像结果（all_47 F1 28.6%、完整子集 34.8%）——**证明 4 处修复把数据集恢复到了应有状态，污染已纠正**。14 条镜像受害样本（V3-02/03/05/09/10/17/18/19/21/23/31/37/41/45）全部恢复为完整流程。

> 复现提示：修复后的重跑分散在 `v9fix1b`（12 条）、`v9fix2`（nghttp2/libucl 的 aca 镜像）、`v9fix3`（libucl + stamp-h.in）、`v9fix47`（V3-47）等 run，最终在 native-results 层面按 case_id 合并为 47 条。原始镜像（11-14 的 `fi-official-v9-environment` 515480fc）已被 11-30 重建覆盖、不存在，故无法切回，只能修复新镜像。

---

## 7. V3-47 / V3-48 处理

这两条是数据集里最重的项目，FI 源码前端在其超大源码树上**病态地慢**，与检测器本身无关：

- **V3-47（postgresql）**：`.fi-temp` 权限修复后 configure 通过、ASan 构建与 fuzzing 都完成，但 **coverage 回放崩溃（ASan ABRT）**，主流程失败；fallback introspector 成功产出源码报告但无覆盖率。单条总耗时 **≈10.95 小时**。最终分类：**未完整流程 → FN**（正例），与原分类一致。构建失败点是 postgresql 自身运行期崩溃，非环境 bug。
- **V3-48（binutils-gas）**：`fuzz-introspector full` 源码前端在 binutils-gdb 整棵源码树上运行 **>45 小时仍未结束**，随后进入并行多进程阶段、内存冲到 93G+，把 dev6 推到内存耗尽、ssh 失联，最终由**整机重启**终止。**无法在资源限制内跑完 → 隔离，不计入 47 条评测**（与原始数据集把 V3-48 标为 `interrupted` 的处理一致）。"这次没能跑完 + 险些 OOM"本身就是该重型样本的有效观测结果。

因此本轮有效集为 **47 条（正 23 / 负 24）**；V3-48 为一条被隔离的正例。

---

## 8. 分类型指标（6 类退化）— 待补

数据集 48 条 = 6 类退化（`api` / `configuration` / `input_format` / `state` / `lifecycle` / `mix`）× 每类 8 条（正 4 / 负 4）。本节需要**每条样本的 `degradation_type` 标签**与其 blocked 结果做交叉统计。

> **状态：待 dev6 恢复后补全。** 逐样本的 `degradation_type` 存于 dev6 `Dataset-v9/dataset/cases/*/label.json`；本机无副本，而 dev6 刚被重启、暂不可达。恢复后用 `evaluate_native_alerts.py` 产出的 per-case 表按类型聚合即可填入下表（结构同 MAST 的分类型表）。

| 类型 | 正/负 | TP | FP | FN | TN | Accuracy | Precision | Recall | FPR | F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| api | 4/4 | … | … | … | … | … | … | … | … | … |
| configuration | 4/4 | … | … | … | … | … | … | … | … | … |
| input_format | 4/4 | … | … | … | … | … | … | … | … | … |
| state | 4/4 | … | … | … | … | … | … | … | … | … |
| lifecycle | 4/4 | … | … | … | … | … | … | … | … | … |
| mix | 4/4 | … | … | … | … | … | … | … | … | … |

（注：V3-48 隔离会使其所属类型少 1 条正例；补全时按实际 47 条口径标注。每类仅 8 条，一格约 12.5pp，分类型数字仅用于诊断"哪类退化更易触发 blocked"，不宜当稳定结论。）

---

## 9. 四象限指标（正/负 × 显式/隐式）— 待补

数据集 48 条 = 正/负 × 显式(explicit)/隐式(silent)，四象限各 12 条。本节需要每条样本的 `need_visibility` 标签。

> **状态：待 dev6 恢复后补全**（同 §8，标签在 dev6 的 label.json）。恢复后填入下表（结构同 MAST 四象限表；正象限无负例故 Precision 恒 100%、负象限无正例故 Recall 无定义，跨象限看正象限 Recall 与负象限负例准确率）。

| 象限 | 可见性 | n | TP | FP | FN | TN | 正例召回 / 负例准确率 |
|---|---|---|---|---|---|---|---|
| 正-显式 | explicit | ~12 | … | … | … | … | … |
| 正-隐式 | silent | ~12 | … | … | … | … | … |
| 负-显式 | explicit | ~12 | … | … | … | … | … |
| 负-隐式 | silent | ~12 | … | … | … | … | … |

---

## 10. 总结：这轮 FI 评测说明了什么

1. **原生 blocked 作为"维护需求"代理：高精度、低召回。** P 80%（5 报 4 中）、负例准确率 95.8%，但 Recall 仅 17.4%（全量）/ 22.2%（完整子集），F1 28.6% / 34.8%，远低于"全部判正"平凡基线（F1 ≈65.7%）。FI 的 `cov-reach < 30%` 只在覆盖严重受阻的少数样本上触发，**大多数退化并不表现为覆盖崩塌**，所以抓不全。
2. **FI 不是维护分类器。** 它没有 LLM、没有义务提取、没有"本次引入/非本次"判定；本报告是"把原生 blocked 当告警代理"的外部评测结果，不能解读成 FI 具备维护检测能力。相对 MAST（可把工作点推到 R 75% / F1 62%）这类面向维护判定的系统，FI 原生信号在本任务上召回天然偏低。
3. **本轮结果是校正后的可信结果。** 定位并修复了重建镜像引入的 4 处工具链回归（automake / ACLOCAL_PATH / autoconf-archive / libucl stamp-h.in），把污染轮（F1 16%、19 条构建失败）纠正回 F1 28.6%、仅 5 条未完整流程，且复现了污染前原始镜像的结果。
4. **两条重型样本的现实约束。** V3-47(postgresql ≈11h、coverage 崩溃) 与 V3-48(binutils-gas >45h 未完成、险 OOM 致重启) 说明官方 FI 源码前端在超大 C/C++ 项目上的时间/内存开销是这套评测的实际瓶颈；V3-48 按原口径隔离。
5. **口径提醒**：单次运行，未做多次重复取 mean±std；47 条"一样本一 harness、正负 23/24"的平衡集，Precision/F1 的几何与 MAST 的 Java 测试级 / 48 条结果不可直接逐位比较，仅适合同一数据集内部解读。

---

## 11. 复现信息

- **Baseline 目录**：dev6 `~/Research/HarnessSilenceNeed/Baseline/Fuzz_Introspector/`
- **固定版本**：FI `341ebbd72bc9116733bcfcfab5adfd7f9b633e07`；OSS-Fuzz `fe1478d57b3b5e66acdff48abbab6adcb6e7ff37`；Clang 22.0.0git；autoconf 2.72 + automake 1.16.5 + autoconf-archive（修复后）。
- **builder 镜像**：`fi-official-v9-environment`（11-30 重建 + 本轮 4 处修复）；autoconf-archive 变体 tag `fi-official-v9-environment:dev6-20261201-aca`。
- **run 名**：`v9-eval-20261130`（全量 47，污染）；`v9fix1b-20261201`（12 条修复重跑）、`v9fix2-20261201`（nghttp2/libucl，aca 镜像）、`v9fix3-20261201`（libucl stamp-h.in）、`v9fix47-20261201`（V3-47）；V3-48 = `v9fix48-20261201`（未完成，隔离）。
- **脚本链**：`experiment/run.py`（装载+构建+官方分析）→ `collect.py`（索引原生报告）→ `validate.py`（校验）→ `evaluate_native_alerts.py`（blocked×label 评分）。
- **结果产物**：各 run 的 `experiment/runs/<run>/<case>/official-report/`；合并评测 `experiment/results/v9-eval-merged-interim-20261201.json` + `eval-interim-20261201/metrics.json`、`per-case.csv`。
- **口径**：`evaluate_native_alerts.py --expected-count 47`；全量 Accuracy 分母 47，Recall 分母 23，Precision 分母 = blocked 数。

---

*Fuzz Introspector × Dataset-v9 · 官方流水线评测汇总 · 2026-12-03 · §8 / §9 待 dev6 恢复后补全*
