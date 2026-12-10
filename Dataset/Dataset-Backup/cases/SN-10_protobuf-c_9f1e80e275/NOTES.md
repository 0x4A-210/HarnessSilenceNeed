# SN-10 — protobuf-c @ 9f1e80e27532

- label: **positive** / explicit / type `state` / introduced_by_this_change = false
- gt_source: `historical_fix`
- M: `9f1e80e27532ca30bca402d026b95683279eba2a`
- M^1: `25174818178d4761f971dab1c47083b892297dc2`
- H: `23e41e3741b65be5f4730b521d1909c4648955a2`
- harness rev: `6debbedd6c475c39b9082da72a0c478592fff70f`
- source: `input/source/` = 89 files; `change.diff` = M^1→M
- harness target: `unpack_fuzzer`

## 退化原因

protobuf-c 旧构建依赖过期的外部 fuzzer 状态，在 M^1 已构建失败（非本次）

## 证据

- H 23e41e374 'protobuf-c: add new fuzzer to fix broken build' drops fuzzing-headers/protobuf-c-fuzzers
- H adds unpack_fuzzer.c using protobuf_c_message_unpack/free_unpacked
- The H^1 build already references the stale external fuzzer state

## 链接

- M: https://github.com/protobuf-c/protobuf-c/commit/9f1e80e27532ca30bca402d026b95683279eba2a
- H: https://github.com/google/oss-fuzz/commit/23e41e3741b65be5f4730b521d1909c4648955a2

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `6debbedd6c47`。
- `verification/` 本轮为源码级核验，未做完整三格构建。

> harness target 说明：H^1 build.sh 产出的目标名是 `fuzzer`（源码来自 Dockerfile 外部 clone 的 `protobuf-c-fuzzers`）；H 新增自包含 `unpack_fuzzer.c`，目标名 `unpack_fuzzer`。`harness.target` 指 H 目标，`target_at_h1` 才是包内 H^1 可构建目标。
