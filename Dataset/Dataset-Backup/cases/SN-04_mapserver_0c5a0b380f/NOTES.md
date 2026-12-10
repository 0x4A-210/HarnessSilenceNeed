# SN-04 — mapserver @ 0c5a0b380fc1

- label: **positive** / explicit / type `state` / introduced_by_this_change = true
- gt_source: `historical_fix`
- M: `0c5a0b380fc172dd23d83fa6bd0aa0eda40b1abf`
- M^1: `8e1775a9257d88088f35869a828533f088f0bfea`
- H: `f19570e6058a611e340ed55a65dfd48be666d4f8`
- harness rev: `582d598054c5d297a371118aab1ce8a0ad7bc95d`
- source: `input/source/` = 4389 files; `change.diff` = M^1→M
- harness target: `mapfuzzer`

## 退化原因

mapserver 把 fuzz 构建和 mapfuzzer 搬进自己的仓库，OSS-Fuzz 旧构建脚本与 config 状态失配

## 证据

- M 0c5a0b38 ('fuzzers/build.sh: move it from oss-fuzz repository') adds fuzzers/build.sh upstream
- M 0c5a0b38's series changes msLoadMap() usage and the config object lifetime in fuzzers/mapfuzzer.c
- H f19570e60 deletes projects/mapserver/build.sh and mapfuzzer.c and makes the Dockerfile use MapServer/fuzzers/build.sh

## 链接

- M: https://github.com/MapServer/MapServer/commit/0c5a0b380fc172dd23d83fa6bd0aa0eda40b1abf
- H: https://github.com/google/oss-fuzz/commit/f19570e6058a611e340ed55a65dfd48be666d4f8

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `582d598054c5`。
- `verification/` 本轮为源码级核验，未做完整三格构建。
