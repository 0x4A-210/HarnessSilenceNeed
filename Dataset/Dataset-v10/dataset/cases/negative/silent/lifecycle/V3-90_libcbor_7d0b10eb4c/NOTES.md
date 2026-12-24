# V3-90 — libcbor @ 7d0b10eb4c59

- label: **negative** / silent / type `lifecycle` / introduced_by_this_change = None
- change: https://github.com/PJK/libcbor/commit/7d0b10eb4c59c9b227f04899741de5db802e06a0 (Make _cbor_builder_append and _cbor_decref_free iterative (#470))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['oss-fuzz/cbor_load_fuzzer.cc'] (target `cbor_load_fuzzer`)

## 理由
本次改动将嵌套容器构建与释放改为迭代实现。旧 harness 经 cbor_load 驱动构建逻辑。固定语料在第 36、39、44、45 行各命中 10800 次，第 40–43 行为零，第 33–35 行无数值记录。已观测的路径支持阴性判断，部分分支仍无命中记录。

## Rationale
The fixed-corpus recording reports 10,800 hits on each of lines 36, 39, 44 and 45, zero hits on lines 40 through 43, and no numeric count on lines 33 through 35. The old harness reaches the changed builder logic. This supports the negative label for the observed path.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 2302,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 0.5,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 942412,
    "gap_covered": [
     4
    ]
   },
   {
    "seed": 2,
    "execs": 940656,
    "gap_covered": [
     4
    ]
   },
   {
    "seed": 3,
    "execs": 929604,
    "gap_covered": [
     4
    ]
   }
  ]
 }
}
```
