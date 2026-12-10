# SN-14 — openjpeg @ 497d58c1ee99

- label: **positive** / silent / type `configuration` / introduced_by_this_change = true
- gt_source: `counterfactual_fix`
- M: `497d58c1ee9980213ec99c0f8d42627e7307c0e5`
- M^1: `4ec0aca4d733a852186bbce82e58043095a372d4`
- H: `—`
- harness rev: `a674a6fac302d829b86829a2909be3bb61cf8eaf`
- source: `input/source/` = 466 files; `change.diff` = M^1→M
- harness target: `opj_decompress_fuzzer_J2K`

## 退化原因

openjpeg M 新增 OPJ_DPARAMETERS_DISABLE_TPSOT_FIX 解码参数；旧 opj_decompress_fuzzer_J2K 从不设置该 flag，新分支不执行（本次）

## 证据

- M 497d58c1 adds OPJ_DPARAMETERS_DISABLE_TPSOT_FIX to opj_dparameters_t / j2k.c
- tests/fuzzers/opj_decompress_fuzzer_J2K.cpp never sets the new flag
- counterfactual fix: set the flag and feed a TPsot/TNsot codestream

## 链接

- M: https://github.com/uclouvain/openjpeg/commit/497d58c1ee9980213ec99c0f8d42627e7307c0e5
- H: (counterfactual)

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `a674a6fac302`，另含构建使用的上游 in-tree fuzzer。
- `verification/` 本轮为源码级核验，未做完整三格构建。
