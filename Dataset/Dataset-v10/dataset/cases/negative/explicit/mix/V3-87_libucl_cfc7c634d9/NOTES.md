# V3-87 — libucl @ cfc7c634d948

- label: **negative** / explicit / type `mix` ['input_format', 'state'] / introduced_by_this_change = None
- change: https://github.com/vstakhov/libucl/commit/cfc7c634d94808cb36bdfea85a4375c79aa9f24f (Fail or clamp numbers that do not fit their integer type)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['tests/fuzzers/ucl_add_string_fuzzer.c'] (target `ucl_add_string_fuzzer`)

## 理由
本次提交（Fail or clamp numbers that do not fit their integer type）在 5 个文件里加固数字处理：新增 ucl_lex_num_mul()（给数字乘以 k/m/g 等倍率后缀前，先检查 *lv > INT64_MAX/mult || *lv < INT64_MIN/mult，溢出则返回 false）与 ucl_lex_double_to_int()（把解析出的 double 转成 int64 前，校验其在 [-2^63, 2^63) 范围内，NaN/越界返回 false）；ucl_parser.c 的数字解析据此改写，ucl_emitter_utils.c/ucl_util.c/ucl.h/lua 同步调整。改动同时横跨两个维度：输入数字字面量的解析与取值语义（input_format）与整数/浮点边界的安全运算（state）。所选行位于 ucl_lex_num_mul 主体：280（溢出前置检查）、284（*lv *= mult 实际相乘）、286（返回 true），ucl_add_string_fuzzer 解析任何带倍率后缀或大数的 UCL 时都会走到（实测覆盖 2470/2467/2467 次）。尽管触及 input_format 与 state 两维，harness 只把字节交给 ucl 解析并按既有契约消费结果，不依赖这两个新内联函数的存在；变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被覆盖。harness 无需修改，属于显式 mix（input_format+state）阴性。

## Rationale
This commit (Fail or clamp numbers that do not fit their integer type) hardens number handling across 5 files: it adds ucl_lex_num_mul() (before multiplying a number by a k/m/g suffix it checks *lv > INT64_MAX/mult || *lv < INT64_MIN/mult and returns false on overflow) and ucl_lex_double_to_int() (before converting a parsed double to int64 it verifies the value is within [-2^63, 2^63) and returns false for NaN/out-of-range); ucl_parser.c's number parsing is rewritten to use them, with matching changes in ucl_emitter_utils.c/ucl_util.c/ucl.h/lua. It spans two dimensions at once: the parsing and value semantics of input number literals (input_format) and safe integer/float boundary arithmetic (state). The selected lines are the body of ucl_lex_num_mul: 280 (the pre-multiply overflow check), 284 (the actual *lv *= mult), 286 (return true), which ucl_add_string_fuzzer reaches for any UCL with a multiplier suffix or large number (measured 2470/2467/2467 hits). Even though it touches input_format and state, the harness only hands bytes to ucl and consumes results per the existing contract, not depending on the two new inline helpers; it builds before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit mix (input_format+state) negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 1982,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
