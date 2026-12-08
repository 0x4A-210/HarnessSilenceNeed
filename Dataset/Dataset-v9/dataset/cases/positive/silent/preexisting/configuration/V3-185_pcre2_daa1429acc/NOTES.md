# V3-185 — pcre2 @ daa1429acc5a

- label: **positive** / silent / type `configuration` / introduced_by_this_change = False
- change: https://github.com/PCRE2Project/pcre2/commit/daa1429acc5aa6ecd0815b8c9198944d363d001f (pcre2test: allow copy, get and getall after replace)
- origin: real_commit; route: head_audit; gt: counterfactual_fix
- harness: intree ['src/pcre2_fuzzsupport.c'] (target `pcre2_fuzzer`)

## 理由
pcre2 的公开编译上下文配置接口 pcre2_set_compile_extra_options() 用于设置编译额外选项,其函数体位于 src/pcre2_context.c:473-474(写入 ccontext->extra_options 后返回 0)。该接口早于本次 M(daa1429a 只改 pcre2test,不碰 pcre2_context.c),故缺口为既有(preexisting)。OSS-Fuzz 的 pcre2_fuzzsupport.c 虽然创建了 compile_context 并调用 pcre2_set_max_pattern_compiled_length,却从不调用 pcre2_set_compile_extra_options,因此这两行在 fuzz 下覆盖率恒为 0,属配置维度缺口。反事实补丁 delta_h 在既有 setter 调用之后加一行 pcre2_set_compile_extra_options(compile_context, 0),可编译、因 extra_options 默认即 0 而不改变编译/匹配语义、不崩溃,使 473-474 两行由 0 变为被覆盖。属隐式 configuration 阳性,锚定自写反事实修复。

## Rationale
pcre2_set_compile_extra_options() is a public compile-context configuration API for setting extra compile options; its body is src/pcre2_context.c:473-474 (writes ccontext->extra_options and returns 0). The API predates M (daa1429a only edits pcre2test and does not touch pcre2_context.c), so the gap is preexisting. The OSS-Fuzz pcre2_fuzzsupport.c creates a compile_context and calls pcre2_set_max_pattern_compiled_length but never calls pcre2_set_compile_extra_options, so these two lines have zero coverage under fuzzing: a configuration-dimension hole. The counterfactual delta_h adds one pcre2_set_compile_extra_options(compile_context, 0) after the existing setter call; it compiles, leaves compile/match semantics unchanged (extra_options already defaults to 0), does not crash, and drives lines 473-474 from 0 to covered. A silent configuration positive anchored on an authored counterfactual fix.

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
    "execs": 1271433,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 2,
    "execs": 1279733,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": 1306640,
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": 1289884,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 2,
    "execs": 1255327,
    "gap_covered": [
     2
    ]
   }
  ]
 },
 "fuzz_Mparent_replay": {
  "without_fix": [
   {
    "seed": 1,
    "execs": "n/a (replay)",
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 2,
    "execs": "n/a (replay)",
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": "n/a (replay)",
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": "n/a (replay)",
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 2,
    "execs": "n/a (replay)",
    "gap_covered": [
     2
    ]
   }
  ]
 },
 "applies_to_parent": true
}
```
