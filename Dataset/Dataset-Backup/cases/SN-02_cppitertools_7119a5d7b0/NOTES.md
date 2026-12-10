# SN-02 — cppitertools @ 7119a5d7b002

- label: **positive** / explicit / type `configuration` / introduced_by_this_change = true
- gt_source: `historical_fix`
- M: `7119a5d7b00228130a47b7554c515bd5b403774f`
- M^1: `60171c0c987f98751f9b06a5e44b3e3733f429bd`
- H: `8a9bb874b32c4ba4dde251575fd5839cf9327430`
- harness rev: `53119ecf113b5137a3dea050b2c4c33911b37d25`
- source: `input/source/` = 121 files; `change.diff` = M^1→M
- harness target: `fuzz_cppitertools`

## 退化原因

cppitertools 把头文件移入 cppitertools/ 子目录，旧 build.sh 的 -I 路径失效

## 证据

- M 7119a5d moves headers into the cppitertools/ subdirectory
- H 8a9bb874b adds `-I./cppitertools` to build.sh
- fuzz_cppitertools.cpp includes cppitertools/*.hpp

## 链接

- M: https://github.com/ryanhaining/cppitertools/commit/7119a5d7b00228130a47b7554c515bd5b403774f
- H: https://github.com/google/oss-fuzz/commit/8a9bb874b32c4ba4dde251575fd5839cf9327430

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `53119ecf113b`。
- `verification/` 本轮为源码级核验，未做完整三格构建。
