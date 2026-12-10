# SN-23 — tidy-html5 @ 27f6aa8b7748

- label: **positive** / silent / type `lifecycle` / introduced_by_this_change = false
- gt_source: `historical_fix`
- M: `27f6aa8b7748d427870bbcb3c939e5649627e3e8`
- M^1: `14223a95a8ee1f0b0d8fa46a5f13fd38aea8b903`
- H: `92736e09a997498a85e65951cede212b7a868045`
- harness rev (H^1): `c4b5be458de98cb8da7e25884a9dc48f8e07abbe`
- source: `input/source/` = 1607 files; `change.diff` = M^1→M
- harness target: `tidy_general_fuzzer`

## 退化原因

tidy-html5 旧 general fuzzer 只解析/设置选项，从不执行 tidyCleanAndRepair / tidyRunDiagnostics / tidySaveBuffer 的文档输出/清理生命周期；M 27f6aa8b 修的 XML pretty printer（PPrintXMLTree 空根节点死循环）只在输出阶段执行，所以永远测不到。缺口在 M^1 已存在，H 92736e09 补上生命周期调用。

## 证据

- H 92736e09 adds tidyCleanAndRepair / tidyRunDiagnostics / tidySaveBuffer to tidy_general_fuzzer.c
- M 27f6aa8b fixes PPrintXMLTree root-with-no-content infinite loop in src/pprint.c
- The H^1 tidy_general_fuzzer never runs the output lifecycle, so the pretty printer is not exercised

## 链接

- M: https://github.com/htacg/tidy-html5/commit/27f6aa8b7748d427870bbcb3c939e5649627e3e8
- H: https://github.com/google/oss-fuzz/commit/92736e09a997498a85e65951cede212b7a868045

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `c4b5be458de9`（H^1）。
- `verification/` 本轮为源码级核验，未做完整三格构建。
