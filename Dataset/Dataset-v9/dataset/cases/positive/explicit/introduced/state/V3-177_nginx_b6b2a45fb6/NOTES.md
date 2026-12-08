# V3-177 — nginx @ b6b2a45fb682

- label: **positive** / explicit / type `state` / introduced_by_this_change = True
- M: `b6b2a45fb6824185889373cc0af070c4a90c1b4a`  (Added r->response_sent flag.)
- M^1: `3c31d3f42129689c5d8837d94fad0e44db9129a8`
- H: `631cb2886ad414202c543e43a084cf60002795cf` (OSS-Fuzz harness fix)
- H^1: `9a07e1dd898862b9ddde18600e553308bbe8086f` (old harness revision)
- source: `input/source/` = 505 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/nginx/fuzz/nginx_fuzzer.cc`, `projects/nginx/build.sh` (target `nginx_fuzzer`)

## 理由
nginx M（Added r->response_sent flag）改变了请求完成状态的判定。OSS-Fuzz 旧 nginx_fuzzer.cc 直接构造 ngx_http_request_t，手工调用 ngx_http_free_request() 和 ngx_http_close_connection()；在新状态标志下请求没有经过 ngx_http_finalize_request()，连接/请求状态在多次迭代间失配并崩溃。H（631cb2886，2021-10-13，'fix and improve fuzzer'）把清理改为 ngx_http_finalize_request(req, NGX_DONE) 和 ngx_close_connection()，并补充 worker_rlimit_nofile。M^1 没有 response_sent 状态，旧清理路径可用，故 introduced=true。属于显式 state 退化。

## Rationale
nginx M ('Added r->response_sent flag') changes request-completion state. The old OSS-Fuzz nginx_fuzzer.cc hand-builds ngx_http_request_t and calls ngx_http_free_request()/ngx_http_close_connection() directly; under the new flag the request is not finalized via ngx_http_finalize_request(), so request/connection state is inconsistent across iterations and crashes. H (631cb2886, 2021-10-13, 'fix and improve fuzzer') switches to ngx_http_finalize_request(req, NGX_DONE) and ngx_close_connection() and adds worker_rlimit_nofile. M^1 lacks response_sent and the old cleanup works, hence introduced=true. Explicit state degradation.

## 证据
- M b6b2a45f adds `r->response_sent` and updates request finalization
- H^1 nginx_fuzzer.cc calls `ngx_http_free_request((ngx_http_request_t*)c2->data, 0)` and `ngx_http_close_connection(c)`
- H 631cb2886 changes these to `ngx_http_finalize_request(req_tmp, NGX_DONE)` (with cleanup=NULL) and `ngx_close_connection(c)`

