# V3-105 — jansson @ e972497b965c

- label: **negative** / silent / type `input_format` / introduced_by_this_change = None
- change: https://github.com/akheron/jansson/commit/e972497b965c165f0f4db29d6f2aab43fde43553 (Merge pull request #776 from akheron/fix-nul-byte-after-token)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['test/ossfuzz/json_load_dump_fuzzer.cc'] (target `json_load_dump_fuzzer`)

## 理由
本次提交（拒绝数字或字面量之后的 NUL 字节：流缓冲区改用显式 buffer_len 而非以 NUL 作为结束标记）修改 jansson 的 src/load.c。改动落在 JSON 解析/序列化的常规路径上；json_load_dump_fuzzer 只调用 jansson 的公开入口并按既有契约消费结果，不触碰被改动的内部状态。固定种子语料回放中改动行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式阴性。

## Rationale
This commit (Reject a NUL byte after a number or literal by tracking an explicit buffer_len instead of using NUL as the terminator) changes jansson's src/load.c. The change lies on the ordinary JSON parse/serialize path; json_load_dump_fuzzer only calls jansson's public entry points and consumes the result per the existing contract, never touching the internal state that was changed. The changed lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 108,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 3467479,
    "gap_covered": [
     5
    ]
   },
   {
    "seed": 2,
    "execs": 3131552,
    "gap_covered": [
     5
    ]
   },
   {
    "seed": 3,
    "execs": 5191894,
    "gap_covered": [
     5
    ]
   }
  ]
 }
}
```
