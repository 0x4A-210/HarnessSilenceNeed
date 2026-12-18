# V3-124 — libevent @ 0797e207839f

- label: **positive** / explicit / type `lifecycle` / introduced_by_this_change = False
- change: https://github.com/libevent/libevent/commit/0797e207839f7cfe1333474dac1745a0973b7a2f (Fixed misaligned address access)
- origin: real_commit; route: fix_anchored; gt: oss_fuzz_fix
- harness: oss ['projects/libevent/http_fuzzer.cc'] (target `http_fuzzer`)
- fix H: https://github.com/google/oss-fuzz/commit/eb1862cc1373cecd35def6a3b1ea5fda3f455945

## 理由
本次提交 M（0797e207，2023-09-02，Fixed misaligned address access）是真实的库代码改动：ws.c 的 get_ws_frame 把 `*((unsigned int *)(in_buffer + pos))` 换成 `memcpy(&mask, in_buffer + pos, sizeof(mask))`，修正未对齐读取，不涉及任何 harness 文件（libevent 的 fuzz 目标不在库仓库里，而在 oss-fuzz 的 projects/libevent/ 下）。本样例把 harness 固定在 oss-fuzz rev f724cfcbe（H^1，2023-10-01，libevent: extend fuzzing suite）：该版 http_fuzzer.cc 在解析完请求后调用 `evhttp_htmlescape(s1.c_str());` 但丢弃返回的堆字符串；evhttp_htmlescape 总会新分配一份转义结果，因此所有通过 `size >= 5`、`maxHeaderSize >= 0` 早退判断且 `http_val != NULL` 的输入每次都会泄漏一块内存（`http_val == NULL` 的早退分支几乎不可达）。用 M^1 语料在 oss-fuzz ASan 构建上回放时，lib(M^1) 与 lib(M) 都有输入被 LeakSanitizer 判为 direct leak 并以 77 退出——这是 harness 自身的资源生命周期错误，早于 M 存在且与 M 无关（M 只改 ws.c，与 http_fuzzer 的调用路径无交集），故 introduced=false。维护者 H（eb1862cc1，2023-10-01，libevent: fix leak in fuzzer，#11054）把返回值存入 tmp_escaped 并 free，同一语料在修复后的 harness 上不再出现泄漏崩溃。

## Rationale
Commit M (0797e207, 2023-09-02, 'Fixed misaligned address access') is a real library change: get_ws_frame in ws.c replaces `*((unsigned int *)(in_buffer + pos))` with `memcpy(&mask, in_buffer + pos, sizeof(mask))` to avoid the unaligned read. It touches no harness file (libevent's fuzz targets live in oss-fuzz under projects/libevent/, not in the library repo). This sample pins the harness at oss-fuzz rev f724cfcbe (H^1, 2023-10-01, 'libevent: extend fuzzing suite'). That http_fuzzer.cc calls `evhttp_htmlescape(s1.c_str());` after parsing and discards the returned heap string; evhttp_htmlescape always allocates a fresh escaped copy, so every input that passes the early returns (size >= 5, maxHeaderSize >= 0, and a non-NULL http_val; the http_val == NULL early return is nearly unreachable) leaks one allocation. Replaying the M^1 corpus on the oss-fuzz ASan build, inputs crash with a LeakSanitizer direct leak and exit code 77 at both lib(M^1) and lib(M): a harness-side resource-lifetime defect that exists before M and is unrelated to it (M only edits ws.c, disjoint from the http_fuzzer call path), hence introduced=false. The maintainer fix H (eb1862cc1, 2023-10-01, 'libevent: fix leak in fuzzer', oss-fuzz PR #11054) stores the result in tmp_escaped and frees it; the same corpus no longer reports leak crashes with the fixed harness.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok",
  "h(fix) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 668,
  "crashes_lib_parent": 599,
  "crashes_lib_M": 599,
  "crashes_fixed_harness_lib_M": 0
 },
 "explicit_signal": "runtime_failure_on_replay"
}
```
