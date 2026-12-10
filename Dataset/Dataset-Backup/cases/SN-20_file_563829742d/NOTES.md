# SN-20 — file @ 563829742dab

- label: **positive** / silent / type `configuration` / introduced_by_this_change = false
- gt_source: `historical_fix`
- M: `563829742dab110431f6b4f00fb3ef69935c6def`
- M^1: `c679f7d45c9820764a30b68d0a61adf202c6df4f`
- H: `1328379d34e684f9a9e0e600ca95d472669c00e9`
- harness rev: `98615176fb2271e0d65b877db1bcfc92ac206098`
- source: `input/source/` = 560 files; `change.diff` = M^1→M
- harness target: `magic_fuzzer`

## 退化原因

file 旧 fuzzer 开 MAGIC_COMPRESS 却不设 MAGIC_NO_COMPRESS_FORK，压缩输入走 fork/外部解压；M 重构内建解压的分配/释放，而这条路径只在 non-fork 模式下执行（非本次）

## 证据

- H 1328379d 'Don't allow libmagic to fork' adds MAGIC_NO_COMPRESS_FORK to both fuzzers
- M 56382974 refactors the built-in uncompress* allocation/freeing in src/compress.c
- MAGIC_NO_COMPRESS_FORK existed before M^1 (added 47382b33, 2022-09-15); the harness never set it

## 链接

- M: https://github.com/file/file/commit/563829742dab110431f6b4f00fb3ef69935c6def
- H: https://github.com/google/oss-fuzz/commit/1328379d34e684f9a9e0e600ca95d472669c00e9

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `98615176fb22`。
- `verification/` 本轮为源码级核验，未做完整三格构建。
