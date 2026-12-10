# SN-12 — upx @ c8515ae862a6

- label: **positive** / explicit / type `mix` / introduced_by_this_change = false
- gt_source: `historical_fix`
- M: `c8515ae862a694857a5a410998f24bc30154bc8b`
- M^1: `a2fa417af9bdbc5658c04fa8d061c46d5bca8511`
- H: `8da89e8506b2dd34d605d9be28c2a735ad82ffd1`
- harness rev: `79faa6d04f872870095806af9a20f368bd6cc11c`
- source: `input/source/` = 878 files; `change.diff` = M^1→M
- harness target: `decompress_packed_file_fuzzer`

## 退化原因

upx 的 build.patch 上下文和 ../src/headers.h 都已失效，构建补丁+头文件两处都要改（非本次）

## 证据

- H 8da89e850 makes the patch apply with --ignore-space-change/--ignore-whitespace and drops ../src/headers.h from all three fuzzers
- H commit title: 'upx: fix build'
- Both the patch context and the header must be fixed

## 链接

- M: https://github.com/upx/upx/commit/c8515ae862a694857a5a410998f24bc30154bc8b
- H: https://github.com/google/oss-fuzz/commit/8da89e8506b2dd34d605d9be28c2a735ad82ffd1

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `79faa6d04f87`。
- `verification/` 本轮为源码级核验，未做完整三格构建。
