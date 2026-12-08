# V3-103 — libplist @ 621886ffc072

- label: **negative** / silent / type `state` / introduced_by_this_change = None
- change: https://github.com/libimobiledevice/libplist/commit/621886ffc072699a530530fe544f828b9b2a8ef8 (xplist: fix memory leak when adding a node to its parent fails)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xplist_fuzzer.cc'] (target `xplist_fuzzer`)

## 理由
本次提交（xplist: 修正向父节点添加节点失败时的内存泄漏）plist_dict_set_item()/plist_array_append_item() 的返回值此前被忽略，失败时子节点既没有挂进树也不会被释放；改动检查返回值并在失败时置 PLIST_ERR_PARSE 后走 err_out 统一清理。这是解析过程中容器状态与错误传播路径的一致性维护。xplist_fuzzer 只把字节交给 plist_from_xml() 并按既有契约消费结果树，不触碰解析器内部状态；固定种子语料回放中上述行被求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式 state 阴性。

## Rationale
This commit (xplist: fix memory leak when adding a node to its parent fails) fixes a defect in libplist's XML plist parser. The changed lines are on the ordinary node_from_xml() path: xplist_fuzzer only hands bytes to plist_from_xml() and consumes the resulting tree per the existing contract, without touching parser-internal state; the selected lines are evaluated on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent state negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 18,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 3369219,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 3285902,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 3269730,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```
