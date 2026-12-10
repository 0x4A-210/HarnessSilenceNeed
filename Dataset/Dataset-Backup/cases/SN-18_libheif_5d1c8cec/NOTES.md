# SN-18 — libheif @ 5d1c8cec4548

- label: **positive** / silent / type `mix` / introduced_by_this_change = true
- gt_source: `counterfactual_fix`
- M: `5d1c8cec45486d8f335fe58cb04f5a662195d865`
- M^1: `6e7c728f3015fc02bea9a30a42e6834bee71c752`
- H: `—`
- harness rev: `a674a6fac302d829b86829a2909be3bb61cf8eaf`
- source: `input/source/` = 795 files; `change.diff` = M^1→M
- harness target: `file_fuzzer`

## 退化原因

libheif M 在 OpenJPEG 插件拒绝 signed-component JPEG 2000；旧 file_fuzzer 用默认插件、不喂该格式，新检查测不到（本次，configuration+input_format）

## 证据

- M 5d1c8cec adds signed-component rejection in decoder_openjpeg.cc
- file_fuzzer uses default plugins and ordinary HEIF inputs
- counterfactual fix: enable OpenJPEG decoder plugin and feed signed-component J2K

## 链接

- M: https://github.com/strukturag/libheif/commit/5d1c8cec45486d8f335fe58cb04f5a662195d865
- H: (counterfactual)

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `a674a6fac302`，另含构建使用的上游 in-tree fuzzer。
- `verification/` 本轮为源码级核验，未做完整三格构建。
