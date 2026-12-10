# SN-05 — s2geometry @ ce8e338067b3

- label: **positive** / explicit / type `lifecycle` / introduced_by_this_change = true
- gt_source: `historical_fix`
- M: `ce8e338067b336acc609f48b40fcf81bdf900a6c`
- M^1: `8b228bdecbae6aeca1d889cbdb884ee23d2a3c32`
- H: `bc8375608b1d90dbdf679878458b83c542cb33f0`
- harness rev: `5f349eb05f026bdac79a18b4b2090f3628ad731a`
- source: `input/source/` = 393 files; `change.diff` = M^1→M
- harness target: `s2_fuzzer`

## 退化原因

s2geometry 删除了 RangeIterator，旧 fuzzer 仍对 MutableS2ShapeIndex 构造 RangeIterator

## 证据

- M ce8e338 deletes a *range_iterator* path (git log --diff-filter=D)
- H bc8375608 drops the s2shapeutil_range_iterator include and the RangeIterator block
- H 5f7d9aad5 had already adapted the MakeIndex call earlier

## 链接

- M: https://github.com/google/s2geometry/commit/ce8e338067b336acc609f48b40fcf81bdf900a6c
- H: https://github.com/google/oss-fuzz/commit/bc8375608b1d90dbdf679878458b83c542cb33f0

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `5f349eb05f02`。
- `verification/` 本轮为源码级核验，未做完整三格构建。
