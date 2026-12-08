# V3-145 — cmark @ 12524114480b

- label: **negative** / explicit / type `input_format` / introduced_by_this_change = None
- change: https://github.com/commonmark/cmark/commit/12524114480b87a1ea16be8e84df5b9945297d02 (Skip the leading spaces of a lazy continuation line)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/cmark-fuzz.c'] (target `cmark_fuzzer`)

## 理由
本次提交（Skip the leading spaces of a lazy continuation line）修改了 src/blocks.c, test/regression.txt。所选的改动行（src/blocks.c:2 行）位于该提交新增/重写的代码里，在解码 harness 的固定语料上被实际执行（预筛实测覆盖），因此这是一个可判定为「显式阴性」的改动：harness 只把输入字节交给库并消费结果，不依赖内部实现细节；库对外行为对合法输入保持一致，变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被语料覆盖。harness 无需修改，属于显式 input_format 阴性。

## Rationale
This commit (Skip the leading spaces of a lazy continuation line) changes src/blocks.c, test/regression.txt. The selected changed lines (src/blocks.c:2 lines) are part of the code the commit adds/rewrites and are actually executed by the harness's fixed corpus (measured during pre-screening), so the change is decidable as an explicit negative: the harness only hands input bytes to the library and consumes its result, not depending on internal implementation details; library behaviour for valid input is unchanged, the harness compiles before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit input_format negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 704,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
