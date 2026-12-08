# V3-98 — pcre2 @ 1e78b7738256

- label: **positive** / silent / type `api` / introduced_by_this_change = True
- change: https://github.com/PCRE2Project/pcre2/commit/1e78b77382564b4cc9991e486652d4b105d8ee35 (Code for variable-length lookbehinds)
- origin: real_commit; route: head_audit; gt: counterfactual_fix
- harness: intree ['src/pcre2_fuzzsupport.c'] (target `pcre2_fuzzer`)

## 理由
本次提交为 pcre2 的可变长后顾(lookbehind)支持新增公开接口 pcre2_set_max_varlookbehind(),用于在编译上下文上设置可变长后顾的最大长度;其函数体位于 src/pcre2_context.c:375-378(设置 ccontext->max_varlookbehind 并返回 0)。OSS-Fuzz 的 pcre2_fuzzsupport.c 在调用 pcre2_compile 时传入 NULL 的 compile_context,且从不调用 pcre2_set_max_varlookbehind,因此该 setter 函数体在 fuzz 下覆盖率恒为 0。反事实补丁 delta_h 在编译前创建一个 compile_context、调用 pcre2_set_max_varlookbehind(ccontext, 64),并把它传给 pcre2_compile,使这四行被驱动(实测由 0 变为被覆盖),且编译与匹配行为不变、无新崩溃。属于本次引入、由库新增公开配置接口而 harness 未使用所引发的隐式 api 阳性,锚定自写反事实修复。

## Rationale
This commit adds the public API pcre2_set_max_varlookbehind() for pcre2's variable-length lookbehind support, setting the maximum variable-lookbehind length on the compile context; its body is src/pcre2_context.c:375-378 (sets ccontext->max_varlookbehind and returns 0). The OSS-Fuzz pcre2_fuzzsupport.c passes a NULL compile_context to pcre2_compile and never calls pcre2_set_max_varlookbehind, so the setter body has zero coverage under fuzzing. The counterfactual delta_h creates a compile_context, calls pcre2_set_max_varlookbehind(ccontext, 64) before compilation, and passes it to pcre2_compile, driving these four lines (measured 0 -> covered) with unchanged compile/match behaviour and no new crash. A silent api positive introduced by this change, caused by the library adding a public configuration API the harness does not use; anchored on an authored counterfactual fix.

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
    "execs": 992465,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 2,
    "execs": 1170155,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": 927614,
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": 2040481,
    "gap_covered": [
     3
    ]
   },
   {
    "seed": 2,
    "execs": 1960323,
    "gap_covered": [
     3
    ]
   }
  ]
 },
 "applies_to_parent": false
}
```
