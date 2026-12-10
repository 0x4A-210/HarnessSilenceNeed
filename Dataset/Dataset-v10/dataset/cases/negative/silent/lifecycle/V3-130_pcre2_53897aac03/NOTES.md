# V3-130 — pcre2 @ 53897aac0361

- label: **negative** / silent / type `lifecycle` / introduced_by_this_change = None
- change: https://github.com/PCRE2Project/pcre2/commit/53897aac0361175613d88897a952e22aafe72814 (Fix recurse with capture return and accept verb (#1062))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['src/pcre2_fuzzsupport.c'] (target `pcre2_fuzzer`)

## 理由
本次提交（递归返回后修复捕获组计数）修改 pcre2 的 src/pcre2_jit_compile.c。改动落在 markdown 解析/渲染的常规路径上：pcre2_fuzzer 只把输入字节与固定配置交给公开入口，按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式阴性。

## Rationale
This commit (Fix capture count after a recursion returns unset groups) changes pcre2's src/pcre2_jit_compile.c. The change lies on the ordinary markdown parse/render path: pcre2_fuzzer only hands input bytes and a fixed configuration to the public entry points and consumes the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent negative.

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
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 1295553,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 1333860,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 1287930,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```
