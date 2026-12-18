# V3-102 — libplist @ f252f243f977

- label: **negative** / silent / type `lifecycle` / introduced_by_this_change = None
- change: https://github.com/libimobiledevice/libplist/commit/f252f243f9774b2b830172b49aa340d6994d8081 (xplist: fix double-free in node_from_xml() error paths)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xplist_fuzzer.cc'] (target `xplist_fuzzer`)

## 理由
本次提交（xplist: 修正 node_from_xml() 错误路径上的双重释放）解析上下文在把子节点挂到父节点之后仍保留 subnode 指针，err_out 标签因此会对同一节点再 plist_free 一次；改动引入 attached 局部变量，把节点交给树之后立刻把 subnode 置空，并让 parent 指向 attached。这是解析上下文与节点所有权（释放责任归属）的一致性问题。xplist_fuzzer 只把字节交给 plist_from_xml() 并按既有契约消费结果树，不触碰解析器内部状态；固定种子语料回放中上述行被求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式 lifecycle 阴性。

## Rationale
This commit (xplist: fix double-free in node_from_xml() error paths) fixes an ownership/lifetime defect in libplist's XML plist parser. The changed lines are on the ordinary node_from_xml() path: xplist_fuzzer only hands bytes to plist_from_xml() and consumes the resulting tree per the existing contract, without touching parser-internal state; the selected lines are evaluated on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent lifecycle negative.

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
    "execs": 8168598,
    "gap_covered": [
     4
    ]
   },
   {
    "seed": 2,
    "execs": 6070253,
    "gap_covered": [
     4
    ]
   },
   {
    "seed": 3,
    "execs": 9209932,
    "gap_covered": [
     4
    ]
   }
  ]
 }
}
```