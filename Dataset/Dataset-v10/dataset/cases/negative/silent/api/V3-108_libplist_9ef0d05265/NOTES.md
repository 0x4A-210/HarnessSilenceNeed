# V3-108 — libplist @ 9ef0d0526519

- label: **negative** / silent / type `api` / introduced_by_this_change = None
- change: https://github.com/libimobiledevice/libplist/commit/9ef0d05265198ede1fd14271ab3f4812d34ebe2e (plist: Handle node_attach/node_insert failures)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xplist_fuzzer.cc'] (target `xplist_fuzzer`)

## 理由
本次提交（plist: 处理 node_attach/node_insert 失败）把节点挂到父节点的操作此前忽略返回值，失败时父指针与链表状态不一致；改动检查 node_attach()/node_insert() 的返回值，失败时记录错误并跳过/回滚挂接，不再继续修改容器；这改变了公开容器 API 在失败路径上的语义，同时维护了容器状态（父指针、兄弟链表）的一致性，归为 api。xplist_fuzzer 只把字节交给 plist_from_xml() 并按既有契约消费结果树，不直接操作解析器内部结构；固定种子语料回放中上述行被大量求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式 api 阴性。

## Rationale
This commit (plist: Handle node_attach/node_insert failures) hardens the failure-path semantics of libplist's public node-container API while keeping parent/sibling state consistent. The selected lines are on the ordinary path exercised whenever xplist_fuzzer parses a document: the harness only hands bytes to plist_from_xml() and consumes the resulting tree per the existing contract, never touching parser-internal structures; the lines are evaluated hundreds to thousands of times on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent api negative.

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
    "execs": 4480677,
    "gap_covered": [
     11
    ]
   },
   {
    "seed": 2,
    "execs": 3589137,
    "gap_covered": [
     11
    ]
   },
   {
    "seed": 3,
    "execs": 2937187,
    "gap_covered": [
     11
    ]
   }
  ]
 }
}
```
