# V3-90 — libcbor @ 7d0b10eb4c59

- label: **negative** / silent / type `lifecycle` / introduced_by_this_change = None
- change: https://github.com/PJK/libcbor/commit/7d0b10eb4c59c9b227f04899741de5db802e06a0 (Make _cbor_builder_append and _cbor_decref_free iterative (#470))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['oss-fuzz/cbor_load_fuzzer.cc'] (target `cbor_load_fuzzer`)

## 理由
本次提交（Make _cbor_builder_append and _cbor_decref_free iterative，PR #470）把 CBOR 解析时构建嵌套结构的过程从递归改为用显式栈的迭代循环，以避免深层嵌套导致爆栈。改动后的 _cbor_builder_append 在 while(ctx->stack->size>0) 循环里按栈顶容器类型分派：definite 数组分支断言 subitems>0、调用 cbor_array_push 接管 subitem、失败则标 creation_failed 并 cbor_decref 回收、成功则 subitems-- 并在归零时弹栈 continue 上溯；indefinite 数组分支与 map 的键/值分支同理。所选行（33-45）是 definite 数组分支的 subitem 接管与栈回退逻辑。这些行属于嵌套容器的构建生命周期管理。cbor_load_fuzzer 把任意字节交给 cbor_load；固定种子语料若只含平坦的简单类型（uint/string），就不会进入嵌套数组分支，故这些行在固定语料上覆盖为 0；随机 fuzz 能构造 0x81 之类的数组头从而走到它们，属于隐式 lifecycle 退化。harness 无需修改，属于 silent lifecycle 阴性。

## Rationale
This commit (Make _cbor_builder_append and _cbor_decref_free iterative, PR #470) rewrites the construction of nested CBOR structures during parsing from recursion to an explicit-stack iterative loop, to avoid stack overflow on deep nesting. The new _cbor_builder_append dispatches on the top container type inside while(ctx->stack->size>0): the definite-array branch asserts subitems>0, calls cbor_array_push to take over the subitem, marks creation_failed and cbor_decref-reclaims on failure, and on success decrements subitems and, when it hits zero, pops the stack and continues upward; the indefinite-array branch and the map key/value branches mirror this. The selected lines (33-45) are the definite-array branch's subitem takeover and stack-unwind logic, part of nested-container build lifecycle management. cbor_load_fuzzer hands arbitrary bytes to cbor_load; if the fixed seed corpus contains only flat simple types (uint/string) it never enters the nested-array branch, so these lines read 0 on it, while random fuzzing can construct array headers such as 0x81 and reach them - a silent lifecycle degradation. No harness change is needed: a silent lifecycle negative.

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
