# SN-24 — rapidjson @ b952a592a480

- label: **positive** / silent / type `mix` / introduced_by_this_change = false
- gt_source: `historical_fix`
- M: `b952a592a480e551517468bbf4794061653b840c`
- M^1: `48fbd8cd202ca54031fe799db2ad44ffa8e77c13`
- H: `9dad89d88a2fc521ffe0953a2002624160c4849f`
- harness rev: `ed0b910714719a2e1689eee57cdde61e37af48fd`
- source: `input/source/` = 632 files; `change.diff` = M^1→M
- harness target: `fuzzer`

## 退化原因

rapidjson 旧构建用外部 fuzzer 且只用默认 parse flags；M 修 RawNumber 长字符类型，只有 kParseNumbersAsStringsFlag 才走该路径（非本次）

## 证据

- H 9dad89d8 'rapidjson: enable extended fuzzer' adds fuzzer.cpp with four flag modes and drops rapidjson-fuzzers/fuzzing-headers
- M b952a592 fixes RawNumber for longer char types in include/rapidjson/reader.h
- The old build only used default flags, so kParseNumbersAsStringsFlag was never set

## 链接

- M: https://github.com/Tencent/rapidjson/commit/b952a592a480e551517468bbf4794061653b840c
- H: https://github.com/google/oss-fuzz/commit/9dad89d88a2fc521ffe0953a2002624160c4849f

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `ed0b91071471`。
- `verification/` 本轮为源码级核验，未做完整三格构建。

> 可复现性：H^1 build.sh 的 `fuzzer.cpp` 与 `fuzzer_seed_corpus.zip` 来自 Dockerfile 里未 pin 的 `guidovranken/rapidjson-fuzzers` 外部 clone，包内没有 fuzzer 源；H 9dad89d 才把它换成自包含 `fuzzer.cpp`。该条 `self_contained=false`。
