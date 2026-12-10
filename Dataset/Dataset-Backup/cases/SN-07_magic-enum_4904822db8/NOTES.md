# SN-07 — magic-enum @ 4904822db877

- label: **positive** / explicit / type `api` / introduced_by_this_change = false
- gt_source: `historical_fix`
- M: `4904822db8770d04444add00a9e155568d3e8bd1`
- M^1: `e1ea11a93d0bdf6aae415124ded6126220fa4f28`
- H: `1de52dc6684b0263c6e13ec830405bffa5a3b148`
- harness rev: `dff23c9f392065e4ef5350f5833873c9f6918277`
- source: `input/source/` = 58 files; `change.diff` = M^1→M
- harness target: `magic_enum_fuzzer`

## 退化原因

magic_enum 的 detail::is_flags_enum 早已移除，旧 fuzzer 在 M^1 就已编译失败

## 证据

- H 1de52dc66 deletes the `is_flags_enum` statement
- git grep is_flags_enum at M^1=4555faa and at M=4904822 returns 0
- H commit title: 'magic-enum: fix build'

## 链接

- M: https://github.com/Neargye/magic_enum/commit/4904822db8770d04444add00a9e155568d3e8bd1
- H: https://github.com/google/oss-fuzz/commit/1de52dc6684b0263c6e13ec830405bffa5a3b148

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `dff23c9f3920`。
- `verification/` 本轮为源码级核验，未做完整三格构建。
