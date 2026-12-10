# SN-08 — lua @ d71fbc3175d3

- label: **positive** / explicit / type `configuration` / introduced_by_this_change = false
- gt_source: `historical_fix`
- M: `d71fbc3175d3f1f9dff89edc3f04cd20447fe091`
- M^1: `c403e456b66ddacf7f8f974323e9cffdfe6365d4`
- H: `1167f8091c7f91cc1c54762e2f980097f2a1ce9d`
- harness rev: `0df9055e78758772f513b6bee34cefeeaa4bd16c`
- source: `input/source/` = 110 files; `change.diff` = M^1→M
- harness target: `fuzz_lua`

## 退化原因

lua 旧 fuzzer 直接调用未声明的 lua_writestringerror，链接/编译失败（非本次）

## 证据

- H 1167f8091 replaces lua_writestringerror with fprintf in l_message
- lua llimits.h defines lua_writestringerror only as a default macro
- H commit title: 'lua: fix undeclared lua_writestringerror'

## 链接

- M: https://github.com/lua/lua/commit/d71fbc3175d3f1f9dff89edc3f04cd20447fe091
- H: https://github.com/google/oss-fuzz/commit/1167f8091c7f91cc1c54762e2f980097f2a1ce9d

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `0df9055e7875`。
- `verification/` 本轮为源码级核验，未做完整三格构建。
