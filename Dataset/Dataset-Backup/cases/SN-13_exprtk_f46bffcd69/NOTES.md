# SN-13 — exprtk @ f46bffcd6966

- label: **positive** / silent / type `api` / introduced_by_this_change = true
- gt_source: `historical_fix`
- M: `f46bffcd6966d38a09023fb37ba9335214c9b959`
- M^1: `806c519c91fd08ba4fa19380dbf3f6e42de9e2d1`
- H: `13d4f6806e477738d9e1a16313a7ca1f0eb77dc1`
- harness rev: `fa242ade7b753238c12df8ed110849d840850216`
- source: `input/source/` = 27 files; `change.diff` = M^1→M
- harness target: `exprtk_fuzzer`

## 退化原因

exprtk 把 loop_runtime_check 改成带虚函数的接口，旧 fuzzer 用的还是普通结构体，新违规回调永远不触发

## 证据

- M f46bffc exprtk.hpp has `virtual void handle_runtime_violation(...)`; the 2022 snapshot had a plain struct loop_runtime_check
- H 13d4f6806 adds timeout_rtc_handler : public exprtk::loop_runtime_check and registers it
- Old harness compiles because the base fields still exist, but the new virtual callback is never provided

## 链接

- M: https://github.com/ArashPartow/exprtk/commit/f46bffcd6966d38a09023fb37ba9335214c9b959
- H: https://github.com/google/oss-fuzz/commit/13d4f6806e477738d9e1a16313a7ca1f0eb77dc1

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `fa242ade7b75`。
- `verification/` 本轮为源码级核验，未做完整三格构建。
