# V3-134 — cmark @ b6232e95c028

- label: **negative** / silent / type `mix` ['api', 'state'] / introduced_by_this_change = None
- change: https://github.com/commonmark/cmark/commit/b6232e95c028eee78cdbc84a608815d6a945909c (Refactor: Use snprintf return value instead of redundant strlen)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/cmark-fuzz.c'] (target `cmark_fuzzer`)

## 理由
本次提交（用 snprintf 返回值替代多余的 strlen）修改 cmark 的 src/commonmark.c。改动落在 markdown 解析/渲染的常规路径上：cmark_fuzzer 只把输入字节与固定配置交给公开入口，按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式阴性。

## Rationale
This commit (Refactor: Use snprintf return value instead of redundant strlen) changes cmark's src/commonmark.c. The change lies on the ordinary markdown parse/render path: cmark_fuzzer only hands input bytes and a fixed configuration to the public entry points and consumes the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent negative.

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
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 4182562,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 4264653,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 4227578,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```
