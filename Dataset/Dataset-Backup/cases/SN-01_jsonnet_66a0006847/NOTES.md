# SN-01 — jsonnet @ 66a000684767

- label: **positive** / explicit / type `api` / introduced_by_this_change = true
- gt_source: `historical_fix`
- M: `66a000684767bf0e2de7152ca38e5f3d75635d46`
- M^1: `e43ca8e958d129094bec58fe06a87be1358aaf42`
- H: `783592ffaea5d7934e86a777c6a19a5fbedcd3c3`
- harness rev: `8170366855c2e68f9382f7526891d801be5e3a7a`
- source: `input/source/` = 4335 files; `change.diff` = M^1→M
- harness target: `convert_jsonnet_fuzzer_regular`

## 退化原因

jsonnet 的 import callback 从返回 char* 改成返回 int（buf/buflen 出参），旧 fuzzer 编译失败

## 证据

- M commit 66a0006 changes the JsonnetImportCallback typedef in include/libjsonnet.h
- H 783592ff carries the new 6-argument int-returning ImportCallback in all three fuzzers
- H^1 harness text uses the old `char*` / `int* success` signature

## 链接

- M: https://github.com/google/jsonnet/commit/66a000684767bf0e2de7152ca38e5f3d75635d46
- H: https://github.com/google/oss-fuzz/commit/783592ffaea5d7934e86a777c6a19a5fbedcd3c3

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `8170366855c2`。
- `verification/` 本轮为源码级核验，未做完整三格构建。
