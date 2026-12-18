# V3-97 ~ V3-144 审计修正记录（2026-12-16）

本次仅修正 **类型标签与元数据/证据一致性**；**阳/阴、显/隐、introduced_by_this_change 等主标签存在疑问的样本未改动**，列在文末待决定。

## 1. 类型重标（16 条，目录同步迁移）

| ID | 原类型 | 新类型 | 依据 |
|---|---|---|---|
| V3-102 | state | lifecycle | 双重释放修复，本质是所有权/释放责任（lifecycle 定义含"所有权"） |
| V3-107 | configuration | api | 新增公开 API `pcre2_get_subject()` 并扩展 match_data 初始化，无编译开关/配置改动 |
| V3-113 | configuration | api | LaTeX 渲染器枚举层级输出修复（公开 API 输出语义变化） |
| V3-114 | api | configuration | C23 下 `bsearch` 结果加 `const` 的编译兼容修正（构建/兼容层面） |
| V3-115 | lifecycle | api | man 渲染器字体转义输出变更（公开 API 输出语义变化） |
| V3-117 | configuration | api | XML 属性空白转义输出变更（公开 API 输出语义变化） |
| V3-119 | lifecycle | api | CommonMark 空列表项渲染输出修复（公开 API 输出语义变化） |
| V3-121 | api | input_format | 仅调整 `||` spoiler 标记的输入语法配对规则 |
| V3-122 | lifecycle | state | 为 `MD_CTX` 增加 `cr_horizon/lf_horizon` 缓存状态并重写行尾扫描 |
| V3-129 | lifecycle | api | 删除公开 API/头文件 `wabt::Decompile`、`wabt/decompiler.h` 导致编译失败 |
| V3-130 | lifecycle | state | JIT 递归捕获组数据布局与 `OP_CREF` ovector 恢复（内部状态一致性） |
| V3-132 | mix(api,input_format) | input_format | 仅调整 permissive autolink 尾部括号解析规则，无 API/状态改动 |
| V3-133 | mix(input_format,state) | input_format | 仅调整 permissive autolink URL 尾部标点保留规则，无 API/状态改动 |
| V3-138 | input_format | configuration | fallthrough 标注 + `-Wimplicit-fallthrough` 编译告警选项，不影响输入格式 |
| V3-140 | api | configuration | 编码匹配宏参数加括号的等价清理（编译宏层面），无 API 语义变化 |
| V3-142 | mix(api,input_format) | api | `cbor_encode_half()` 编码结果语义修复；输入语法未变 |

同时修正 **V3-131**（保持 mix）：`mix_components` 由字符串 `"api (...)+ state/buffer (...)"` 改为数组 `["api","state"]`，rationale/NOTES 去掉 `state/buffer` 写法。

以上样本的 `label.json.degradation_type/mix_components`、`rationale.zh/en`、`NOTES.md` 标题行与理由已同步更新；目录已按 `<类别>/<类型>/` 迁移；README 的样本类型列与类型分布表已按实际目录重算（类型配额因此不再为每类 32 条）。

## 2. 元数据 / 证据修正

- **V3-97**：`M_parent` 按上游 commit 校验改为 `1e053c698b7ff8f7b4cc3c7c6e9945b72c3d5286`（原 label/experiments 里的 `6a8b5bc4…` 是错误值）；`uniqueness.patch_id` 填为真实 `git patch-id --stable` 值 `093318f61a1c5caf5b16df7dca1e2839b8a90fa4`；`discovery_route` 由非枚举值 `manual_analysis` 改为 `head_audit`；`event_key.harness` 改为实际 harness 路径；删除 H=null 时残留的 `H/H_symbols_in_diff`；`coverage_data.delta_h` 指向实际存在的 `verification/counterfactual_fix.diff` 并补齐该补丁文件（对 harness 增加两个 setter 调用，patch dry-run 通过）；修正 NOTES 顶部错误的 `REAL-13`、harness、gt、fix H 信息。`event_key.gap_signature` 当时为 `sha256:TBD`（生成公式未知，且 V3-97 主标签/gap 待定）；2026-12-17 二轮重标为 api 后已按公式 `sha256(json.dumps(blockers + [harness], sort_keys=True))` 重算补齐（见 §3）。
- **V3-99**：evidence/rationale/NOTES 的回放命中数由过期的 `31892/10704` 改为 verification 实际记录的 `33668/11589`。
- **V3-101**：evidence/rationale 不再声称全部 9 行被语料覆盖；改为如实记录 replay 覆盖 8/9、line 2296 回放 0 次 / fuzz seed 1 命中 1 次。
- **V3-104**：rationale/NOTES 的"隐式 state 阴性"改为与实际类型一致的 `input_format`。
- **V3-108**：保持 `api`，重写 rationale 说明公开容器 API 失败路径语义变化（修正"向上传播错误"的错误表述——相关函数返回 void）。
- **V3-110**：命中次数表述由 "hundreds to thousands" 改为实际范围 74–265 次/行（约 1275 总命中）。
- **V3-116**：去除模板措辞"解码 harness"，改为 pcre2 harness。
- **V3-120**：补齐空 `gap.blockers`（编译失败原因）；`meta.H` 及 `urls.H` 补全为真实 oss-fuzz 修复提交 `9c0f1229b74e908026991c9f7d9efbb1db75f5c3`（Libmicrohttpd2 fix build (#16516)）；`verification.strict_git.H` 同步补全；"任何 fuzzer 都不产出"改为 "fuzz_crypto_int 目标不产出"。
- **V3-124**：evidence/rationale 补上遗漏的 `http_val == NULL` 早退分支（并说明其几乎不可达）。
- **V3-125**：补齐空 `gap.blockers`（`scrub_message` 8→11 参编译失败）；`H_symbols_in_diff` 由空数组补为 `["msg_lame_empty","msg_lame_referral"]`。
- **V3-126 / V3-142**：`case.json.build_script` 修正为实际存在的 `input/harness/oss-fuzz-project/build.sh`。
- **V3-128 / V3-143**：模板措辞"解码 harness"分别改为 HTTP/2 解析 harness / XML 解析 harness（V3-109 的 zstd `stream_decompress` 确实为解码 harness，保留）。
- **V3-136**：evidence 中 M^1 改动文件补上 `src/node.h`（已向 GitHub API 核对上游 commit）；gap 引用的报错文本 "no such input files" 修正为 "no input files"。
- **V3-137**：`njs_array_t` 符号错误修正为 `njs_arr_t`（label 与 `verification/experiments.json` 同步）。
- **V3-142**：rationale 的"显式 mix"错误改为"隐式 api"；evidence 的 "hit 20 times" 改为 verification 实际数值（replay 49 次；fuzz 三个 seed 114/1817/210 次）。
- **V3-144**：`meta.diff_stats` 修正为 M 的 11 个 diff 文件（原为 H 的 3 个 harness 文件且 `files`/`files_changed` 类型颠倒）；`source_file_count` 由 3 改为实际 676；`input_layout_note` 改为与真实目录结构一致；`urls.M_parent` 与 `label.verification.strict_git.M_parent` 补全 40 位哈希；`compile_matrix` 三个 sha 字段补全（原被截断为 12 位）；`verification/verification.json` 统一更名为 `verification/experiments.json` 并与 `label.verification` 保持一致；`case.json.build_script` 修正为 `input/harness/oss-fuzz/fuzz/Makefile`；NOTES 标题由 H 哈希改为 M 哈希 `ecc1b5ef974d`。
- **`meta.source_file_count`（19 条）/ V3-97 `diff_stats`**（2026-12-17 二轮复查补充）：按 `git ls-tree` 中 `input/source/` 实际文件数校正 V3-97/98/99/100/101/107/109/116/126/127/128/130/135/138/139/140/141/142/143 的 `source_file_count`（其中 V3-109/138 原值偏小，其余偏大）；V3-97 的 `meta.diff_stats` 中 `files`/`files_changed` 类型颠倒（与 V3-144 同类问题），已改为 `files: 6` 和 6 个文件的 `files_changed` 列表。
- **README**：更新 16 条重标样本 + V3-131 的类型列；类型分布表按实际 192 个目录重算并注明原始配额已被本次重标打破。
- 已全量校验：48 个 case 的 JSON 均可解析；label 与目录路径（阳/阴、显/隐、类型、introduced）全部一致；`label.verification == verification/experiments.json` 全部成立；git 索引总条目数与 HEAD 树相比 +1（新增 V3-97 补丁 + V3-144 experiments.json − 旧 verification.json）。

## 3. 二轮修正（2026-12-17）：主标签 / 类型遗留项处理

一轮审计中列为“待决定”的 7 条已按语义核对结论修正并迁移目录：

| ID | 原标签 | 新标签 | 依据 |
|---|---|---|---|
| V3-97 | 阳·隐·introduced·mix(api,state,configuration) | 阳·隐·introduced·api | `expat/CMakeLists.txt:91` 默认 `EXPAT_DTD=ON`（第 224 行映射 `XML_DTD`），accounting/entity-tracking 在常规解析路径执行；仅两个 `XML_SetBillionLaughsAttackProtection*` setter（xmlparse.c:2527/2539）0 覆盖。重写 gap/evidence/rationale/verification（去掉错误的“未开启 XML_DTD / 1000+ 行 0 覆盖”说法），补 `urls`，并按新 blockers 计算 `gap_signature` |
| V3-100 | 阴·隐·state | 阳·隐·introduced·api | M 新增导出 API `yaml_set_max_nest_level()`（include/yaml.h:1471；src/parser.c:171-175），harness projects/libyaml/libyaml_parser_fuzzer.c 未调用（grep 0）→ 新 API 0 覆盖；补 gap/event_key/static_analysis |
| V3-111 | 阴·隐·mix(api,state) | 阳·隐·introduced·mix(api,state) | M 新增静态 API `LZ4_decompress_incomplete()`（lib/lz4.h:650；lib/lz4.c:2735-2750）与 incomplete_input 路径（lib/lz4.c:2237）；所选 harness ossfuzz/round_trip_stream_fuzzer.c 只用 `LZ4_decompress_safe_continue`（line 107），M 另行更新了 ossfuzz/decompress_fuzzer.c（line 85）。补 gap/event_key/static_analysis |
| V3-112 | 阴·隐·configuration | 阳·隐·introduced·api | M 新增公开 API `json_set_alloc_funcs2()/json_get_alloc_funcs2()` 与 `json_realloc_t`（src/jansson.h:405-414；src/memory.c:84-105），harness 未调用（grep 0）。补 gap/event_key/static_analysis；重写 rationale（原误按 strbuffer 重构叙述） |
| V3-143 | 阴·显·state | 阴·显·configuration | 纯移除 malloc_fcn 返回值的显式 cast（C/C++ 兼容清理，与 V3-114/V3-140 同类）；rationale/evidence 改为如实记录固定语料覆盖 4/5（xmlparse.c:6926 hits=0，patch_cov=0.8），不再声称 5 行全覆盖 |
| V3-106 | 阴·隐·state | 阴·隐·api | `strlen→title[0]` 等价重构，位于公开渲染入口 cmark_render_commonmark 的 S_render_node（src/commonmark.c:432/449），与其它渲染输出类阴性（V3-113/115/117/119）一致归为 api；rationale/evidence 同步更新 |
| V3-134 | 阴·隐·mix(api,state) | 阴·隐·api | `snprintf` 返回值替代 `strlen` 的等价重构，位于 src/commonmark.c:229 的 S_render_node；同上归为 api；去除 mix_components |

V3-100/111/112 的 gt_source 由 `experiment` 改为 `static_analysis`（新增 API 未被 harness 调用由源码/harness 静态核对确认，未跑反事实实验；verification 增加 `static_analysis` 段）。README 的样本类型列、类型分布表与维度分布同步重算（阳性 99 / 阴性 93；api 41 / configuration 32 / input_format 34 / state 30 / lifecycle 28 / mix 27）。

## 4. 记录在案、未能在本地解决的遗留

- V3-137 的 `compile_matrix` 是源码级断言而非真实构建（`secs:null` 等），需在带构建环境处重跑；
- `dataset.json` 已按当前 192 条 case 重新生成（替换原先的 v9/48 条旧清单）。
