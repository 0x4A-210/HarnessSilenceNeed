# SN-22 — lighttpd @ 43ecb481d731

- label: **positive** / silent / type `state` / introduced_by_this_change = false
- gt_source: `historical_fix`
- M: `43ecb481d7314c1bedd5a7a041da2117c07cb731`
- M^1: `e166259137b56dbe55e0cb89e519024d11ccf30b`
- H: `beaa8d72d0237815b327d53a8446724563a1f143`
- harness rev (H^1): `66aadcdbb503e33b0a8e3a7db8d7cb38000f4633`
- source: `input/source/` = 336 files; `change.diff` = M^1→M
- harness target: `fuzz_request`

## 退化原因

M 43ecb48 在 `http_header_parse_hoff()` 里重写 header 展开并改请求状态处理；H^1 harness 只构建 fuzz_burl/fuzz_utils，从不构造 `request_st` 或调用 header 解析，M 的改动永远执行不到。H beaa8d72d 新增 `fuzz_request.c` 并调用 header 解析。缺口在 M^1 已存在。

## 证据

- M 43ecb48 unfolds header fields in http_header_parse_hoff() (src/http_header.c) and changes request state handling
- H^1 build.sh only builds fuzz_burl and fuzz_utils; no request/header parser target exists
- H beaa8d72d adds fuzz_request.c and a fuzz_request build target that calls http_header_parse_hoff/http_request_headers_process

## 链接

- M: https://github.com/lighttpd/lighttpd1.4/commit/43ecb481d7314c1bedd5a7a041da2117c07cb731
- H: https://github.com/google/oss-fuzz/commit/beaa8d72d0237815b327d53a8446724563a1f143

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `66aadcdb`（H^1）。
- `verification/` 本轮为源码级核验，未做完整三格构建。

> harness target 说明：H^1 build.sh 只编 `fuzz_burl`/`fuzz_utils`；`fuzz_request` 是 H 新增目标，H^1 快照中不存在。
