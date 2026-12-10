# V3-56 — pcre2 @ 05aafb2e308e

- label: **positive** / silent / type `api` / introduced_by_this_change = True
- change: https://github.com/PCRE2Project/pcre2/commit/05aafb2e308e5529e3fd5fed45bae253eebed75b (Implement pcre2_set_max_pattern_compiled_length() and set this limit in the fuzzer)
- origin: real_commit_lib_hunks_only; route: coupled_split; gt: coupled_commit
- harness: intree ['src/pcre2_fuzzsupport.c'] (target `pcre2_fuzzer`)
- fix H: https://github.com/PCRE2Project/pcre2/commit/05aafb2e308e5529e3fd5fed45bae253eebed75b

## 理由
本次提交为 pcre2 新增运行期接口 pcre2_set_max_pattern_compiled_length()：在编译上下文上设置『模式编译后占用的最大字节数』上限，并在 pcre2_compile() 里当 re_blocksize 超过该上限时返回错误；OSS-Fuzz 曾被超大模式拖垮，故同一提交把 fuzzer（pcre2_fuzzsupport.c）改为在其 compile_context 上调用该 setter 设 10MB 上限。本样本按路径拆分：change.diff 只含库侧改动（新增 setter、max_pattern_compiled_length 字段、编译期检查），harness 保持 M^1 状态——即从不调用该 setter。于是 ccontext->max_pattern_compiled_length 恒为默认（不限制），新 setter 的函数体（pcre2_context.c:359-360）在定额 fuzz 下覆盖恒为 0，而编译与匹配一切正常、无新崩溃。为新增的编译配置接口设定上限属于编译上下文初始化中新增的一步，harness 未跟进，故为本次引入的隐式 api 退化。维护者在同一耦合提交的 harness 部分补上了该调用，因此本样本真值来源为该耦合提交的 harness 改动；施加该修复后，fuzzer 每次迭代都调用 setter，缺口行被覆盖。

## Rationale
This commit adds the run-time API pcre2_set_max_pattern_compiled_length() to pcre2: it sets, on the compile context, an upper bound on the bytes a compiled pattern may occupy, and pcre2_compile() returns an error when re_blocksize exceeds it; because OSS-Fuzz was being swamped by huge patterns, the same commit changed the fuzzer (pcre2_fuzzsupport.c) to call this setter with a 10MB limit on its compile_context. This sample is split by path: change.diff carries only the library hunks (the new setter, the max_pattern_compiled_length field, the compile-time check), while the harness is kept at M^1 and so never calls the setter. ccontext->max_pattern_compiled_length therefore stays at the default (unlimited), the body of the new setter (pcre2_context.c:359-360) has zero coverage under the budgeted fuzzing, and compilation and matching work as before with no new crash. Configuring this new compile option is a step the harness should take when initialising the compile context but does not, so it is an introduced silent api degradation. The maintainer added exactly that call in the harness part of the same coupled commit, so the ground truth is that harness change; once the fix is applied the fuzzer calls the setter on every iteration and the gap lines are covered.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok",
  "h(fix) x lib(M)": "ok"
 },
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 1270423,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 2,
    "execs": 1279735,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": 1372175,
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": 1282079,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 2,
    "execs": 1323811,
    "gap_covered": [
     2
    ]
   }
  ]
 },
 "applies_to_parent": false
}
```
