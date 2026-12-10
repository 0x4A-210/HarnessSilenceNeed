# V3-186 — pcre2 @ 0705b4a358ec

- label: **positive** / silent / type `api` / introduced_by_this_change = False
- change: https://github.com/PCRE2Project/pcre2/commit/0705b4a358eca084a1e6159efa29cbf6d3aea095 (cosmetic: remove an unused #define)
- origin: real_commit; route: head_audit; gt: counterfactual_fix
- harness: intree ['src/pcre2_fuzzsupport.c'] (target `pcre2_fuzzer`)

## 理由
pcre2_substitute() 是 pcre2 既有的公开替换接口,其入口守卫位于 src/pcre2_substitute.c:753(检查 code==NULL 或 blength==NULL)与 758(检查魔数)。本次 M(0705b4a3)仅删除一个未用的 #define,不触及 pcre2_substitute.c,故缺口为既有(preexisting)。OSS-Fuzz 的 pcre2_fuzzsupport.c 会 compile/jit/match/dfa_match,却从不调用 pcre2_substitute,因此该替换入口在 fuzz 下覆盖率恒为 0,属 api 维度缺口。反事实补丁 delta_h 在既有 'if (code != NULL)' 块内,用模式创建一个 match_data 并以合法 code、非空 blength 调用一次 pcre2_substitute;两条守卫行(753、758)随之被求值(由 0 变为被覆盖),且因 code 合法而顺利落过、不改变匹配输出、不崩溃。属隐式 api 阳性,锚定自写反事实修复。

## Rationale
pcre2_substitute() is a long-standing public substitution API; its entry guards are src/pcre2_substitute.c:753 (checks code==NULL or blength==NULL) and :758 (magic-number check). M (0705b4a3) only removes an unused #define and does not touch pcre2_substitute.c, so the gap is preexisting. The OSS-Fuzz pcre2_fuzzsupport.c does compile/jit/match/dfa_match but never calls pcre2_substitute, so the substitution entry has zero coverage under fuzzing: an api-dimension hole. The counterfactual delta_h, inside the existing 'if (code != NULL)' block, creates a match_data from the pattern and calls pcre2_substitute once with a valid code and non-NULL blength; both guard lines (753,758) are then evaluated (0 -> covered) and, with a valid code, fall through without changing match output or crashing. A silent api positive anchored on an authored counterfactual fix.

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
    "execs": 1261455,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 2,
    "execs": 1248251,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": 1264977,
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": 1160548,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 2,
    "execs": 1145148,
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
