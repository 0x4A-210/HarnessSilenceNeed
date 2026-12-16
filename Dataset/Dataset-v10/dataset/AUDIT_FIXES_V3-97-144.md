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

- **V3-97**：`M_parent` 按上游 commit 校验改为 `1e053c698b7ff8f7b4cc3c7c6e9945b72c3d5286`（原 label/experiments 里的 `6a8b5bc4…` 是错误值）；`uniqueness.patch_id` 填为真实 `git patch-id --stable` 值 `093318f61a1c5caf5b16df7dca1e2839b8a90fa4`；`discovery_route` 由非枚举值 `manual_analysis` 改为 `head_audit`；`event_key.harness` 改为实际 harness 路径；删除 H=null 时残留的 `H/H_symbols_in_diff`；`coverage_data.delta_h` 指向实际存在的 `verification/counterfactual_fix.diff` 并补齐该补丁文件（对 harness 增加两个 setter 调用，patch dry-run 通过）；修正 NOTES 顶部错误的 `REAL-13`、harness、gt、fix H 信息。**`event_key.gap_signature` 仍为 `sha256:TBD`**：该字段的生成公式未知，且 V3-97 主标签/gap 待定，留待重标时重算。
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
- **README**：更新 16 条重标样本 + V3-131 的类型列；类型分布表按实际 192 个目录重算并注明原始配额已被本次重标打破。
- 已全量校验：48 个 case 的 JSON 均可解析；label 与目录路径（阳/阴、显/隐、类型、introduced）全部一致；`label.verification == verification/experiments.json` 全部成立；git 索引总条目数与 HEAD 树相比 +1（新增 V3-97 补丁 + V3-144 experiments.json − 旧 verification.json）。

## 3. 待决定（本次未改动主标签 / 未强行归类）

主标签（阳/阴、显/隐、introduced）与语义存在矛盾的 5 条，建议老师定夺后重标/迁移目录或替换样本：

| ID | 当前标签 | 问题 |
|---|---|---|
| V3-97 | 阳·隐·introduced·mix(api,state,configuration) | `EXPAT_DTD` 默认 ON，configuration/state 说法不成立，仅两 setter 0 覆盖；更像 `api`。另有 gap_signature TBD、假称 ~1000 行 0 覆盖等 rationale 事实错误需一并重写 |
| V3-100 | 阴·隐·state | 新增导出 API `yaml_set_max_nest_level()` 未被 harness 调用、0 覆盖，patch_cov 行集漏统计该 API；应为 阳·隐·api |
| V3-111 | 阴·隐·mix(api,state) | 新增公开 API `LZ4_decompress_incomplete()` 与新路径 harness 不可达（M 自己更新了另一个 fuzzer）；应为 阳·隐 |
| V3-112 | 阴·隐·configuration | 新增公开 API `json_set_alloc_funcs2/json_get_alloc_funcs2` 未调用/不可达；应为 阳·隐·api 左右 |
| V3-143 | 阴·显·state | `patch_cov=0.8`（line 6926 hits=0）与"5 行全覆盖"矛盾；纯去 cast 标 state 无依据 |

无合适 6 类之一的纯重构/纯语法改动（类型暂留原值，建议替换案例或由老师确定归类）：
- V3-106（原 state）：`strlen→title[0]` 等价重构，无状态语义变化。
- V3-134（原 mix(api,state)）：`snprintf` 返回值替代 `strlen` 的等价内部重构。

其它已记录但未强行改动的事项：
- V3-109、V3-125 的类型归类偏边界（本次未改）。
- V3-137 的 `compile_matrix` 是源码级断言而非真实构建（`secs:null`），需要重跑构建才能补实测。
- `dataset.json` 仍为仓库原有旧清单（name 写 v9、size 48，早于本次修改），本次未重新生成。
