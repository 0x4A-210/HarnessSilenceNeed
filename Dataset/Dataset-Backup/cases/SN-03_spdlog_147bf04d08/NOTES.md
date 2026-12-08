# SN-03 — spdlog @ 147bf04d08cd

- label: **positive** / silent / type `api` / introduced_by_this_change = True
- M: `147bf04d08cd3348a0991eb1bb61a5488f860e01`  (Merge pull request #1196 from gabime/backtrace_support)
- M^1: `3adfeeec3ed0131c3f07bfc7bb1f4003bb2eb981`
- H: `016072db6865b49ab9785a27c65e630cfc8e8b45` (OSS-Fuzz harness fix)
- H^1: `b189f869ca652fff80c5876ea28a44fb1d694a58` (old harness revision)
- source: `input/source/` = 127 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/spdlog/log_fuzzer.cc`, `projects/spdlog/build.sh` (target `log_fuzzer`)

## 理由
spdlog M（merge PR #1196 backtrace_support）加入公共 API spdlog::enable_backtrace()/dump_backtrace() 以及 details::backtracer。OSS-Fuzz 旧 log_fuzzer.cc 只解析 FuzzedDataProvider 并调用 spdlog::info()，从不开启或导出 backtrace，因此新引入的 backtracer 构造/add/foreach_pop 与 logger::enable_backtrace/dump_backtrace_ 全部没有调用点。H（016072db6，2020-07-17）新增 fuzz/backtrace_fuzzer.cc，显式调用 enable_backtrace(n)、循环 debug()、再 dump_backtrace()。gcov 实测：旧 harness 下 backtracer 构造函数与 add() 命中 0；修复 harness 下 ctor 命中 3、add 命中 84396、spdlog-inl/logger-inl 的 enable/dump 各命中 3。新 API 由 M 引入、旧 harness 未覆盖，属于隐式 api 退化。

## Rationale
spdlog M (merge PR #1196 backtrace_support) adds the public API spdlog::enable_backtrace()/dump_backtrace() and details::backtracer. The old OSS-Fuzz log_fuzzer.cc only calls spdlog::info() and never enables or dumps a backtrace, so the newly introduced backtracer ctor/add/foreach_pop and logger::enable_backtrace/dump_backtrace_ have no call sites at runtime. H (016072db6, 2020-07-17) adds fuzz/backtrace_fuzzer.cc, which calls enable_backtrace(n), debug(...) in a loop, and dump_backtrace(). gcov: with the old harness the backtracer ctor and add() have 0 hits; with the fixed harness the ctor has 3 hits, add() 84396, and spdlog-inl/logger-inl enable/dump each 3. The new API is introduced by M and not covered by the old harness: silent api degradation.

## 证据
- M=147bf04d merges PR #1196, adding enable_backtrace/dump_backtrace to spdlog.h and details::backtracer
- H^1 log_fuzzer.cc includes only spdlog.h and calls spdlog::info(format_string, size_arg, int_arg, string_arg); no backtrace call
- H=016072db6 adds projects/spdlog/fuzz/backtrace_fuzzer.cc calling enable_backtrace/debug/dump_backtrace
- gcov: old harness backtracer ctor/add = 0 calls; fixed harness ctor=3, add=84396, enable_backtrace=3, dump_backtrace=3

