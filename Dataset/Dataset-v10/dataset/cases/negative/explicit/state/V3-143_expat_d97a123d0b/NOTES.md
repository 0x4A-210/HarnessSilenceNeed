# V3-143 — expat @ d97a123d0b48

- label: **negative** / explicit / type `state` / introduced_by_this_change = None
- change: https://github.com/libexpat/libexpat/commit/d97a123d0b48f6a36f3bcc1984b4c287243718fc (Stop casting void* results from calls to .malloc_fcn (#553))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['expat/fuzz/xml_parse_fuzzer.c'] (target `xml_parse_fuzzer_UTF-8`)

## 理由
本次提交（Stop casting void* results from calls to .malloc_fcn (#553)）修改了 expat/lib/xmlparse.c。所选的改动行（expat/lib/xmlparse.c:5 行）位于该提交新增/重写的代码里，在 XML 解析 harness 的固定语料上被实际执行（预筛实测覆盖），因此这是一个可判定为「显式阴性」的改动：harness 只把输入字节交给库并消费结果，不依赖内部实现细节；库对外行为对合法输入保持一致，变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被语料覆盖。harness 无需修改，属于显式 state 阴性。

## Rationale
This commit (Stop casting void* results from calls to .malloc_fcn (#553)) changes expat/lib/xmlparse.c. The selected changed lines (expat/lib/xmlparse.c:5 lines) are part of the code the commit adds/rewrites and are actually executed by the harness's fixed corpus (measured during pre-screening), so the change is decidable as an explicit negative: the harness only hands input bytes to the library and consumes its result, not depending on internal implementation details; library behaviour for valid input is unchanged, the harness compiles before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit state negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 5772,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 0.8
}
```
