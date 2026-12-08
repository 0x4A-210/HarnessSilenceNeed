# V3-82 — pcre2 @ 49d26bca0069

- label: **negative** / silent / type `configuration` / introduced_by_this_change = None
- change: https://github.com/PCRE2Project/pcre2/commit/49d26bca00694ae940adde6d8bd056d8bfc168fa (pcre2_dfa_match: fix the PCRE2_DFA_RESTART plausibility check (#1091))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['src/pcre2_fuzzsupport.c'] (target `pcre2_fuzzer`)

## 理由
本次提交修正 pcre2_dfa_match 中 PCRE2_DFA_RESTART 的合理性检查(数量计算有误),并在 wscount 超 INT_MAX 时钳制为 INT_MAX(workspace 用 int 索引)。pcre2_fuzzer 编译并多模式匹配,DFA 路径被随机模式/主题驱动;改动落在 dfa_match 主路径判断与钳制,变更前后均可编译、固定语料回放无新崩溃、语料覆盖该行,常规路径语义不变。harness 无需修改,属隐式 configuration 阴性。

## Rationale
Fixes the PCRE2_DFA_RESTART check in pcre2_dfa_match and clamps wscount to INT_MAX. pcre2_fuzzer compiles and matches in multiple modes; the change is on main-path conditionals/clamp in dfa_match, builds before/after, replay has no new crash, corpus covers the line, normal path unchanged. Silent configuration negative.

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
    "execs": 904934,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 920714,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 871038,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```
