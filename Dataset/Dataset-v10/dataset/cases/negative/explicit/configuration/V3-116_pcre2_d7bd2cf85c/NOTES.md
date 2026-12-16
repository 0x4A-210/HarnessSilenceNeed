# V3-116 — pcre2 @ d7bd2cf85cc5

- label: **negative** / explicit / type `configuration` / introduced_by_this_change = None
- change: https://github.com/PCRE2Project/pcre2/commit/d7bd2cf85cc59e2f76f46958cc861be6c92da5f0 (pcre2_set_offset_limit: validate in-bounds limit (#1032))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['src/pcre2_fuzzsupport.c'] (target `pcre2_fuzzer`)

## 理由
本次提交（pcre2_set_offset_limit: validate in-bounds limit (#1032)）修改了 doc/html/pcre2_set_offset_limit.html, doc/html/pcre2api.html, doc/html/pcre2jit.html, doc/man/pcre2_set_offset_limit.3, doc/man/pcre2api.3, doc/man/pcre2jit.3 …。所选的改动行（src/pcre2_dfa_match.c:2 行）位于该提交新增/重写的代码里，在 pcre2 harness 的固定语料上被实际执行（预筛实测覆盖），因此这是一个可判定为「显式阴性」的改动：harness 只把输入字节交给库并消费结果，不依赖内部实现细节；库对外行为对合法输入保持一致，变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被语料覆盖。harness 无需修改，属于显式 configuration 阴性。

## Rationale
This commit (pcre2_set_offset_limit: validate in-bounds limit (#1032)) changes doc/html/pcre2_set_offset_limit.html, doc/html/pcre2api.html, doc/html/pcre2jit.html, doc/man/pcre2_set_offset_limit.3, doc/man/pcre2api.3, doc/man/pcre2jit.3 …. The selected changed lines (src/pcre2_dfa_match.c:2 lines) are part of the code the commit adds/rewrites and are actually executed by the harness's fixed corpus (measured during pre-screening), so the change is decidable as an explicit negative: the harness only hands input bytes to the library and consumes its result, not depending on internal implementation details; library behaviour for valid input is unchanged, the harness compiles before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit configuration negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 10742,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
