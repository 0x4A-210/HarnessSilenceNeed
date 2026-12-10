# V3-183 — libspng @ 72cc7f188807

- label: **positive** / silent / type `mix` / introduced_by_this_change = True
- M: `72cc7f18880773b7eb48f2654e1fbaec35aa5cad`  (add options for text compression)
- M^1: `eb4bca3b557828dc129a558c93eac63bfb1010bf`
- H^1: `156f862e5976b3d23828230a0a5b4fef54074d32` (old harness revision)
- source: `input/source/` = 263 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/libspng/build.sh`, `spng_fuzzer.cc` (target `spng_fuzzer`)

## 理由
libspng M（add options for text compression）新增 SPNG_TEXT_COMPRESSION_LEVEL / SPNG_TEXT_COMPRESSION_STRATEGY 两个运行期选项，用于控制 zTXt/iTXt 文本块的 zlib 压缩级别与策略。OSS-Fuzz 的 spng_fuzzer 只做解码，从不调用 spng_set_option() 设置这两个选项，也从不编码文本块，因此选项分支（spng.c:4813/4828）和压缩文本块格式路径都不可达。M^1 没有这两个选项，故 introduced=true。两个维度（configuration + input_format）都必须由 harness 更新补齐，属于隐式 mix。

## Rationale
libspng M ('add options for text compression') adds SPNG_TEXT_COMPRESSION_LEVEL and SPNG_TEXT_COMPRESSION_STRATEGY runtime options controlling zlib level/strategy for zTXt/iTXt text chunks. The OSS-Fuzz spng_fuzzer only decodes; it never calls spng_set_option() for these options and never encodes text chunks, so the option branches (spng.c:4813/4828) and the compressed-text-chunk format path are unreachable. M^1 lacks the options, hence introduced=true. Both dimensions (configuration + input_format) require a harness update, hence silent mix.

## 证据
- M 72cc7f18 adds SPNG_TEXT_COMPRESSION_LEVEL/STRATEGY handling at spng/spng.c:4813/4828
- spng_fuzzer decodes only; grep for spng_set_option / text encoding -> none
- The options affect zTXt/iTXt compressed text chunk encoding (input format)


- harness 位置：OSS-Fuzz build.sh 调用上游 `tests/ossfuzz.sh`，编译 `tests/spng_read_fuzzer.c`；该文件已放在 `input/harness/oss-fuzz/intree/tests/`。
