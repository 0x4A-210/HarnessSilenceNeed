# V3-114 — cmark @ 93e4801bd39a

- label: **negative** / silent / type `configuration` / introduced_by_this_change = None
- change: https://github.com/commonmark/cmark/commit/93e4801bd39ac6ce859a24fbbaef043c2cc8daab (Fix bsearch usage with C23)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/cmark-fuzz.c'] (target `cmark_fuzzer`)

## 理由
本次提交（Fix bsearch usage with C23）修改 cmark 的 src/utf8.c。改动落在 markdown 解析/渲染的常规路径上：cmark_fuzzer 只把输入字节与固定配置交给公开入口，按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。本次改动为 C23 下的 bsearch const 用法兼容修正，属于编译/构建兼容性层面的 configuration；harness 无需修改，属于隐式 configuration 阴性。

## Rationale
This commit (Fix bsearch usage with C23) changes cmark's src/utf8.c. The change lies on the ordinary markdown parse/render path: cmark_fuzzer only hands input bytes and a fixed configuration to the public entry points and consumes the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. The change is a C23 compatibility fix (const-qualified bsearch result), classified as configuration at the build/compatibility level. No harness change is needed: a silent configuration negative.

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
    "execs": 4267529,
    "gap_covered": [
     3
    ]
   },
   {
    "seed": 2,
    "execs": 4121744,
    "gap_covered": [
     3
    ]
   },
   {
    "seed": 3,
    "execs": 4137933,
    "gap_covered": [
     3
    ]
   }
  ]
 }
}
```