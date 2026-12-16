# V3-110 — libplist @ d0e6ef114aef

- label: **negative** / silent / type `api` / introduced_by_this_change = None
- change: https://github.com/libimobiledevice/libplist/commit/d0e6ef114aef98c410e59e30cc203489ddf3ba52 (plist: Improve plist_dict_get_item() to safely iterate key/value pairs)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xplist_fuzzer.cc'] (target `xplist_fuzzer`)

## 理由
本次提交（plist: 让 plist_dict_get_item() 安全地遍历键值对）此前遍历字典时假定 key/value 一定成对出现，遇到只有 key 或只有 value 的畸形链表会越界；改动按节点类型逐步前进并在类型不匹配时提前返回。这属于容器遍历状态机与对外查询接口的健壮性维护。xplist_fuzzer 只把字节交给 plist_from_xml() 并按既有契约消费结果树，不直接操作解析器内部结构；固定种子语料回放中上述行每行被求值 74–265 次（8 行合计约 1275 次，见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式阴性。

## Rationale
This commit (plist: Improve plist_dict_get_item() to safely iterate key/value pairs) hardens libplist's node container handling. The selected lines are on the ordinary path exercised whenever xplist_fuzzer parses a document: the harness only hands bytes to plist_from_xml() and consumes the resulting tree per the existing contract, never touching parser-internal structures; the lines are evaluated 74–265 times per line (about 1,275 in total) on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent negative.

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
    "execs": 3648369,
    "gap_covered": [
     8
    ]
   },
   {
    "seed": 2,
    "execs": 4291153,
    "gap_covered": [
     8
    ]
   },
   {
    "seed": 3,
    "execs": 3681496,
    "gap_covered": [
     8
    ]
   }
  ]
 }
}
```
