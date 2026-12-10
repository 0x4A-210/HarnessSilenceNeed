# SN-21 — boost-filesystem @ b6ecf3013d86

- label: **positive** / silent / type `input_format` / introduced_by_this_change = false
- gt_source: `historical_fix`
- M: `b6ecf3013d86215e82797aae3241c6d2fb7147a1`
- M^1: `0c8931b74f91038ed80ce9192c83f6721d30c3d5`
- H: `2e468d0493242da1e4eaefbc4abcdfdbe5196d8a`
- harness rev: `a4082c829e3c8ba7a058ff9273664a7e61359ebd`
- source: `input/source/` = 156 files; `change.diff` = M^1→M
- harness target: `boost_filesystem_fuzzer`

## 退化原因

boost.filesystem 旧 fuzzer 把路径输入截到 5/3 字符；M 新增 v4 replace_filename / remove_filename_and_trailing_separators，长名分支永远不触达（非本次）

## 证据

- H 2e468d04 'remove arbitrary string length limits'
- M b6ecf301 adds v4 path::replace_filename and remove_filename_and_trailing_separators
- The 5/3-character caps predate M and are independent of it

## 链接

- M: https://github.com/boostorg/filesystem/commit/b6ecf3013d86215e82797aae3241c6d2fb7147a1
- H: https://github.com/google/oss-fuzz/commit/2e468d0493242da1e4eaefbc4abcdfdbe5196d8a

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `a4082c829e3c`。
- `verification/` 本轮为源码级核验，未做完整三格构建。
