# V3-55 — libcbor @ dd5676a5971e

- label: **positive** / silent / type `state` / introduced_by_this_change = True
- change: https://github.com/PJK/libcbor/commit/dd5676a5971eaff9d8cf1f737c9844db0a5a1e05 (Add cbor_structurally_equal for encoding-level item comparison (#408))
- origin: real_commit; route: head_audit; gt: counterfactual_fix
- harness: intree ['oss-fuzz/cbor_load_fuzzer.cc'] (target `cbor_load_fuzzer`)

## 理由
本次提交为 libcbor 新增公开接口 cbor_structurally_equal()(src/cbor/common.c:169-293),对两棵已解码的 cbor_item_t 树做 encoding 级结构比较:switch 遍历 int/bytestring/string/array/map/tag/float_ctrl 全部主类型,ARRAY(228-239)与 MAP(241-259)分支逐元素递归比较。这是依赖整棵树已完整构造之后的状态进行的一致性判定,属 state 维度。OSS-Fuzz 的 cbor_load_fuzzer.cc 只做 decode/describe/serialize/copy,从不调用该函数,因此这段本次新增的比较逻辑在 fuzz 下覆盖率恒为 0。反事实补丁 delta_h 在 cbor_copy(item) 之后调用 cbor_structurally_equal(item, copied):拷贝保持原编码,两棵树结构必然一致,从而执行到各类型分支的相等路径;调用以 (void) 丢弃返回值,行为不变、不崩溃。已在 M 验证可编译(M^1 无该符号,链接失败,符合 introduced 语义)。属本次引入、由 harness 不比较 item 而导致的隐式 state 阳性。

## Rationale
This commit adds the public API cbor_structurally_equal() to libcbor (src/cbor/common.c:169-293), an encoding-level structural comparison of two decoded cbor_item_t trees: the switch walks every major type (int/bytestring/string/array/map/tag/float_ctrl), with the ARRAY (228-239) and MAP (241-259) bodies recursing element-by-element. It is a consistency judgement over the fully constructed tree state, so it is a state gap. The OSS-Fuzz cbor_load_fuzzer.cc only decodes/describes/serialises/copies and never calls it, so this newly introduced comparison is 0-covered under fuzzing. The counterfactual delta_h calls cbor_structurally_equal(item, copied) right after cbor_copy(item): a copy preserves the encoding, so the two trees are structurally identical and each type branch runs its positive path; the call discards its result ((void)), so behaviour is unchanged and nothing crashes. Verified to compile at M (M^1 lacks the symbol, link fails, as expected for an introduced API). A silent state positive introduced by this change, caused by the harness never comparing items.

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
    "execs": 448476,
    "gap_covered": [
     0,
     0
    ]
   },
   {
    "seed": 2,
    "execs": 883169,
    "gap_covered": [
     0,
     0
    ]
   },
   {
    "seed": 3,
    "execs": 844904,
    "gap_covered": [
     0,
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": 806234,
    "gap_covered": [
     7,
     8
    ]
   },
   {
    "seed": 2,
    "execs": 740646,
    "gap_covered": [
     7,
     8
    ]
   }
  ]
 },
 "applies_to_parent": false
}
```
