# SN-20 — libass @ 4df64d060a8a

- label: **positive** / silent / type `configuration` / introduced_by_this_change = True
- M: `4df64d060a8a89b2cd54678190426079bb9d49a6`  (libass/ass_render: add ASS_OVERRIDE_BIT_BLUR to ASS_OverrideBits)
- M^1: `cfa8c2e93d84554aed78808d819b5da53f60ab2a`
- H^1: `bd848023c1eaaa8232f6233644af07a1bcc3f452` (old harness revision)
- source: `input/source/` = 126 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/libass/build.sh`, `intree/fuzz/fuzz.c` (target `libass_fuzzer`)

## 理由
libass M（add ASS_OVERRIDE_BIT_BLUR to ASS_OverrideBits）新增覆盖位 `ASS_OVERRIDE_BIT_BLUR = 1<<11`（libass/ass.h:200），并在 ass_render.c:984 用它把对话事件的 Blur 覆盖为样式值。OSS-Fuzz 的 in-tree fuzzer（fuzz/fuzz.c）从不调用 ass_set_selective_style_override(_enabled)，所以 `requested` 恒为 0，携带 BLUR 位的分支（ass_render.c:984）永不执行。H 不存在（无真实 OSS-Fuzz 修复），构造的 harness 更新会开启 selective style override 并置 BLUR 位。M^1 无该位，故 introduced=true。属于隐式 configuration（运行期选项从未设置）。

## Rationale
libass M ('add ASS_OVERRIDE_BIT_BLUR to ASS_OverrideBits') adds the override bit `ASS_OVERRIDE_BIT_BLUR = 1<<11` (libass/ass.h:200) and uses it at ass_render.c:984 to override Blur on dialogue events. The OSS-Fuzz in-tree fuzzer (fuzz/fuzz.c) never calls ass_set_selective_style_override(_enabled), so `requested` is always 0 and the branch carrying the BLUR bit (ass_render.c:984) is never executed. There is no real OSS-Fuzz H; a counterfactual harness update enables selective style override with the BLUR bit. M^1 has no such bit, hence introduced=true. Silent configuration degradation (a runtime option never set).

## 证据
- M 4df64d0 adds ASS_OVERRIDE_BIT_BLUR = 1<<11 at libass/ass.h:200
- M uses it at libass/ass_render.c:984: `if (requested & ASS_OVERRIDE_BIT_BLUR)`
- fuzz/fuzz.c never calls ass_set_selective_style_override -> requested is 0
- grep of the harness for selective_style_override -> none
- M^1 cfa8c2e9 has no ASS_OVERRIDE_BIT_BLUR in ASS_OverrideBits

## 说明
libass 的 OSS-Fuzz 使用上游仓库内的 fuzz/fuzz.c（编为 fuzz_ossfuzz -> libass_fuzzer），build.sh 不调用 ass_set_selective_style_override，故该 override 位不可达。harness 取 oss-fuzz projects/libass@bd848023c（2022-09-21，M=2024-09 之前最近一次 libass harness 修订）。

