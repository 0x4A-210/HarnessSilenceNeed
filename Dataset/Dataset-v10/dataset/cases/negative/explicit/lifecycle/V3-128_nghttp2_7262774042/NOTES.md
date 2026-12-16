# V3-128 — nghttp2 @ 7262774042b8

- label: **negative** / explicit / type `lifecycle` / introduced_by_this_change = None
- change: https://github.com/nghttp2/nghttp2/commit/7262774042b8f2cebfa2c80784e87f9d2d66e02a (Merge pull request #3000 from nghttp2/seed-fallback)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/fuzz_target.cc'] (target `nghttp2_fuzzer`)

## 理由
本次提交（Merge pull request #3000 from nghttp2/seed-fallback）修改了 lib/nghttp2_session.c, lib/nghttp2_time.c, lib/nghttp2_time.h。所选的改动行（lib/nghttp2_session.c:1 行）位于该提交新增/重写的代码里，在 HTTP/2 解析 harness 的固定语料上被实际执行（预筛实测覆盖），因此这是一个可判定为「显式阴性」的改动：harness 只把输入字节交给库并消费结果，不依赖内部实现细节；库对外行为对合法输入保持一致，变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被语料覆盖。harness 无需修改，属于显式 lifecycle 阴性。

## Rationale
This commit (Merge pull request #3000 from nghttp2/seed-fallback) changes lib/nghttp2_session.c, lib/nghttp2_time.c, lib/nghttp2_time.h. The selected changed lines (lib/nghttp2_session.c:1 lines) are part of the code the commit adds/rewrites and are actually executed by the harness's fixed corpus (measured during pre-screening), so the change is decidable as an explicit negative: the harness only hands input bytes to the library and consumes its result, not depending on internal implementation details; library behaviour for valid input is unchanged, the harness compiles before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit lifecycle negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 136,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
