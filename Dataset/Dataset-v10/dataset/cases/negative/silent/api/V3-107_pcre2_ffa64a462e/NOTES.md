# V3-107 — pcre2 @ ffa64a462e1d

- label: **negative** / silent / type `api` / introduced_by_this_change = None
- change: https://github.com/PCRE2Project/pcre2/commit/ffa64a462e1d31b2c8afd15634e1e4f7072e0a71 (Add pcre2_get_subject (#1002))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['src/pcre2_fuzzsupport.c'] (target `pcre2_fuzzer`)

## 理由
本次提交（新增 pcre2_get_subject() 并扩展 pcre2_match_data 的字段初始化）修改 pcre2 的 src/pcre2_match_data.c。本次改动新增公开 API pcre2_get_subject() 并扩展 pcre2_match_data 的字段初始化，按公开 API 语义变化归为 api；pcre2_fuzzer 只把输入字节交给公开入口并按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式 api 阴性。

## Rationale
This commit (Add pcre2_get_subject and initialise the new pcre2_match_data fields) changes pcre2's src/pcre2_match_data.c. The change adds the public API pcre2_get_subject() and extends pcre2_match_data field initialisation, classified as api (public API semantic change); pcre2_fuzzer only hands input bytes to the public entry points and consumes the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent api negative.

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
    "execs": 606471,
    "gap_covered": [
     13
    ]
   },
   {
    "seed": 2,
    "execs": 643771,
    "gap_covered": [
     13
    ]
   },
   {
    "seed": 3,
    "execs": 582897,
    "gap_covered": [
     13
    ]
   }
  ]
 }
}
```