# V3-70 — libcbor @ d5222afb97ef

- label: **positive** / silent / type `lifecycle` / introduced_by_this_change = True
- change: https://github.com/PJK/libcbor/commit/d5222afb97ef6fa3b71e25176b954f85736c4598 (Add cbor_map_get with parameterized equality function (#409))
- origin: real_commit; route: head_audit; gt: counterfactual_fix
- harness: intree ['oss-fuzz/cbor_load_fuzzer.cc'] (target `cbor_load_fuzzer`)

## 理由
本次提交为 libcbor 新增公开接口 cbor_map_get(map,key,eq)(src/cbor/maps.c:127-139):线性扫描 map 的键值对(133),用调用者提供的谓词测试每个 key(134),命中则返回 cbor_incref(pairs[i].value)(135)——一个按契约须由调用者 cbor_decref 释放的持有引用;未命中返回 NULL(138)。这是典型的引用生命周期(借出-归还)路径。OSS-Fuzz 的 cbor_load_fuzzer.cc 从不做 map 查找(grep cbor_map_get -> 0),因此该本次新增的引用生命周期在 fuzz 下覆盖率恒为 0。反事实补丁 delta_h 在 item 为非空 map 时,用 cbor_map_handle 取首个 pair 的 key,调用 cbor_map_get(item,key,cbor_structurally_equal):扫描(133-134)执行,key 等于自身而命中,cbor_incref 触发(135),随后立即 cbor_decref 归还引用,严格符合 API 契约。行为不变、无泄漏。已在 M 验证可编译(M^1 无该符号,链接失败,符合 introduced 语义)。属本次引入、由 harness 不做 map 查找而导致的隐式 lifecycle 阳性。

## Rationale
This commit adds the public API cbor_map_get(map, key, eq) to libcbor (src/cbor/maps.c:127-139): it linearly scans the map pairs (133), tests each key with the caller's predicate (134), and on a hit returns cbor_incref(pairs[i].value) (135) - an owned reference the caller must release with cbor_decref per contract; on no match it returns NULL (138). This is a textbook borrowed/returned reference lifecycle. The OSS-Fuzz cbor_load_fuzzer.cc never performs a map lookup (grep cbor_map_get -> 0), so this newly introduced reference lifecycle is 0-covered under fuzzing. The counterfactual delta_h, for a non-empty map item, takes the first pair's key via cbor_map_handle and calls cbor_map_get(item, key, cbor_structurally_equal): the scan (133-134) runs, the key equals itself so the entry is found and cbor_incref fires (135), and the returned reference is immediately cbor_decref'd, exactly as the contract requires. Behaviour is unchanged and leak-free. Verified to compile at M (M^1 lacks the symbol, link fails, as expected for an introduced API). A silent lifecycle positive introduced by this change, caused by the harness never looking up map keys.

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
    "execs": 683467,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 2,
    "execs": 577045,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": 596384,
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": 909413,
    "gap_covered": [
     4
    ]
   },
   {
    "seed": 2,
    "execs": 695515,
    "gap_covered": [
     4
    ]
   }
  ]
 },
 "applies_to_parent": false
}
```
