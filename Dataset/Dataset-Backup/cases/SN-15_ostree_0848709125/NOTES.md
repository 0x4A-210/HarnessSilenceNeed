# SN-15 — ostree @ 08487091256b

- label: **positive** / silent / type `input_format` / introduced_by_this_change = true
- gt_source: `historical_fix`
- M: `08487091256b93493f8d692e37ab3d892c758da1`
- M^1: `23113fbfb6dae92a80e3495d6688caa4196b3e9a`
- H: `57357b479357c897a7bedc77168fa206c5eb5fe5`
- harness rev: `6b7bed42881453ff866b152a3987c4958bca29b0`
- source: `input/source/` = 858 files; `change.diff` = M^1→M
- harness target: `fuzz-bootconfig`

## 退化原因

ostree 新增 boot counting 格式，旧 build.sh 没有 bootconfig 目标

## 证据

- M 08487091 'sysroot: Support boot counting for boot entries'
- H 57357b479 adds fuzz-bootconfig.c and the build.sh loop entry
- H^1 build.sh only iterates repo bsdiff

## 链接

- M: https://github.com/ostreedev/ostree/commit/08487091256b93493f8d692e37ab3d892c758da1
- H: https://github.com/google/oss-fuzz/commit/57357b479357c897a7bedc77168fa206c5eb5fe5

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `6b7bed428814`。
- `verification/` 本轮为源码级核验，未做完整三格构建。

> harness target 说明：H^1 build.sh 只编 `fuzz-repo`/`fuzz-bsdiff`；`fuzz-bootconfig` 是 H 新增目标，`fuzz-bootconfig.c` 不在 H^1 快照中，已从 `harness.files` 移除。
