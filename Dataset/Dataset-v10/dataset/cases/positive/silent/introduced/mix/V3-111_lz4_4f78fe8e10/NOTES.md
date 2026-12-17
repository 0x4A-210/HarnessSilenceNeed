# V3-111 — lz4 @ 4f78fe8e1001

- label: **positive** / silent / type `mix` ['api', 'state'] / introduced_by_this_change = True
- change: https://github.com/lz4/lz4/commit/4f78fe8e100103214f2f1a8e51dd6e0ab648d5d5 (lz4: LZ4_decompress_incomplete() decodes the beginning of a block, before the rest is available)
- origin: real_commit; route: forward_scan; gt: static_analysis
- harness: intree ['ossfuzz/round_trip_stream_fuzzer.c'] (target `round_trip_stream_fuzzer`)

## 理由
本次提交新增静态 API LZ4_decompress_incomplete()（声明在 lib/lz4.h:650，采用 LZ4LIB_STATIC_API；定义在 lib/lz4.c:2735-2750），并在 LZ4_decompress_generic 中新增 incomplete_input 路径（lib/lz4.c:2237）。当前 in-tree harness ossfuzz/round_trip_stream_fuzzer.c（固定为 M^1 版本）只用 LZ4_decompress_safe_continue（第 107 行）解压，从未调用 LZ4_decompress_incomplete，因此新 API 与 incomplete 路径不可达。M 自己更新了另一个 fuzzer ossfuzz/decompress_fuzzer.c（第 13 行 include、第 85 行调用）来调用该 API——说明新的 API 需要改动 harness 才能用上。编译前后均 ok，4743 条语料回放 0→0 崩溃；已记录的 patch_cov 4/4（lz4.c:2265/2266/2312/2444）是常规路径上的既有行，不是新 API。仅做静态分析、未跑反事实：属于本次引入、涉及新 API 与新输入路径的隐式 mix(api,state) 阳性。

## Rationale
This commit adds the static API LZ4_decompress_incomplete() (declared at lib/lz4.h:650 under LZ4LIB_STATIC_API, defined at lib/lz4.c:2735-2750) and the incomplete_input path of LZ4_decompress_generic (lib/lz4.c:2237). The in-tree harness ossfuzz/round_trip_stream_fuzzer.c (pinned at M^1, unchanged by M) decompresses only through LZ4_decompress_safe_continue (line 107) and never calls LZ4_decompress_incomplete, so the new API and incomplete path are unreachable. M itself updates another fuzzer, ossfuzz/decompress_fuzzer.c (include at line 13, call at line 85), to call the new API — confirming that a harness change is needed. Both builds compile ok and replay shows 0->0 crashes (4743 inputs); the recorded patch coverage (4/4 selected lines: lib/lz4.c:2265,2266,2312,2444) is on pre-existing lines of the ordinary path, not the new API. Static analysis only (counterfactual not run): a silent mix(api,state) positive introduced by this change.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 4743,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "static_analysis": {
  "gap": "lib/lz4.c:2735-2750; lib/lz4.c:2237",
  "counterfactual_coverage": "not_run"
 }
}
```
