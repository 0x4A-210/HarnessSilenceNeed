# SN-19 — libgit2 @ 1d4ac46fc4b5

- label: **positive** / silent / type `api` / introduced_by_this_change = false
- gt_source: `counterfactual_fix`
- M: `1d4ac46fc4b5076e4e8002714a0110c09506ef37`
- M^1: `0551dfd4ad989b6a3d5683c0d4cf326c6efef929`
- H: `—`
- harness rev: `a674a6fac302d829b86829a2909be3bb61cf8eaf`
- source: `input/source/` = 15606 files; `change.diff` = M^1→M
- harness target: `config_file_fuzzer`

## 退化原因

libgit2 M 暴露 git_config_backend_from_string/from_values；旧 config_file_fuzzer 只用文件打开，新 API 未被调用（非本次）

## 证据

- M 1d4ac46f exposes git_config_backend_from_string/from_values
- fuzzers/config_file_fuzzer.c never calls the new backend APIs
- counterfactual fix: call both APIs on the fuzz input

## 链接

- M: https://github.com/libgit2/libgit2/commit/1d4ac46fc4b5076e4e8002714a0110c09506ef37
- H: (counterfactual)

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `a674a6fac302`，另含构建使用的上游 in-tree fuzzer。
- `verification/` 本轮为源码级核验，未做完整三格构建。
