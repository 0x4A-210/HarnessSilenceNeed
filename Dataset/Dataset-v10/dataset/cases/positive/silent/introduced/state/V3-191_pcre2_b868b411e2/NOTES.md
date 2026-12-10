# V3-191 — pcre2 @ b868b411e218

- label: **positive** / silent / type `state` / introduced_by_this_change = True
- change: https://github.com/PCRE2Project/pcre2/commit/b868b411e2180e39f1c66828db3c5fb13a654bbe (Add new API function pcre2_set_optimization() for controlling enabled optimizations (#471))
- origin: real_commit; route: head_audit; gt: counterfactual_fix
- harness: intree ['src/pcre2_fuzzsupport.c'] (target `pcre2_fuzzer`)

## 理由
本次提交为 pcre2 的编译上下文新增公开接口 pcre2_set_optimize(),对上下文的 optimization_flags 位掩码做状态迁移:PCRE2_OPTIMIZATION_NONE 清零、PCRE2_OPTIMIZATION_FULL 置为 PCRE2_OPTIMIZATION_ALL,逐个 directive(AUTO_POSSESS 等)则按位开关(src/pcre2_context.c:414-443)。这是带状态的优化开关集合,后续编译会读取该状态决定优化行为。OSS-Fuzz 的 pcre2_fuzzsupport.c 虽创建了 compile_context(第 421 行)并调用 pcre2_set_max_pattern_compiled_length,却从不调用 pcre2_set_optimize,因此该 setter 的入口守卫(416)、switch(419)与 FULL 分支(425-426)在 fuzz 下覆盖率恒为 0。反事实补丁 delta_h 在既有 setter 之后调用一次 pcre2_set_optimize(compile_context, PCRE2_OPTIMIZATION_FULL),使 416/419/425/426 被执行(由 0 变为被覆盖);由于默认 optimization_flags 本就是 PCRE2_OPTIMIZATION_ALL,FULL 不改变编译/匹配输出、不崩溃。属本次引入、由库新增状态型优化接口而 harness 未使用所引发的隐式 state 阳性,锚定自写反事实修复。

## Rationale
This commit adds the public pcre2_set_optimize() for pcre2's compile context, performing state transitions on the context's optimization_flags bitmask: PCRE2_OPTIMIZATION_NONE clears it, PCRE2_OPTIMIZATION_FULL sets it to PCRE2_OPTIMIZATION_ALL, and per-directive values (AUTO_POSSESS etc.) toggle individual bits (src/pcre2_context.c:414-443). This is a stateful optimization-switch set whose value later drives compile-time optimisation. The OSS-Fuzz pcre2_fuzzsupport.c creates a compile_context (line 421) and calls pcre2_set_max_pattern_compiled_length but never calls pcre2_set_optimize (grep -> 0), so the new guard (416), switch (419) and FULL case (425-426) have zero coverage under fuzzing. The counterfactual delta_h calls pcre2_set_optimize(compile_context, PCRE2_OPTIMIZATION_FULL) after the existing setter; lines 416/419/425/426 execute (0 -> covered). The default optimization_flags is already PCRE2_OPTIMIZATION_ALL, so FULL is a behavioural no-op: compile/match output unchanged, no crash. A silent state positive introduced by this change, caused by the library adding a stateful optimisation API the harness does not use; anchored on an authored counterfactual fix.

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
    "execs": 1045948,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 2,
    "execs": 992967,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": 977537,
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": 960123,
    "gap_covered": [
     4
    ]
   },
   {
    "seed": 2,
    "execs": 1013640,
    "gap_covered": [
     4
    ]
   }
  ]
 },
 "applies_to_parent": false
}
```
