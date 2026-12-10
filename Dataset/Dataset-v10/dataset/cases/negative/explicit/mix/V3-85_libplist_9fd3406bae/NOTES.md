# V3-85 — libplist @ 9fd3406baec5

- label: **negative** / explicit / type `mix` ['api', 'lifecycle'] / introduced_by_this_change = None
- change: https://github.com/libimobiledevice/libplist/commit/9fd3406baec5997d386cdb4c7492117604ba0a70 (Fix leaks and crashes on allocation failure)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xplist_fuzzer.cc'] (target `xplist_fuzzer`)

## 理由
本次提交（Fix leaks and crashes on allocation failure）系统性地加固分配失败路径：在 bplist.c 引入 bplist_node_new() 包装（node_create 失败时记录并释放 data，再把 NULL 返回给调用方，避免继续用空节点）；在 plist.c 重写整棵树的释放逻辑为无需额外内存的迭代式深度优先遍历（先用 node_first_child 一路走到最深子节点，再 node_detach 逐级回收，因此释放过程本身不会因 OOM 失败而泄漏整棵树）；jplist.c/xplist.c 补相应检查。改动同时横跨两个维度：一是对外错误传播语义（api：失败时返回 NULL/负值而不是崩溃），二是对象生命周期与内存回收（lifecycle：树的创建与释放）。xplist_fuzzer 会在内存受限下随机触发分配失败；所选 plist.c 的迭代释放行（444/446/448/451/453/454/455）在固定语料上被实际执行（实测覆盖 92~8472 次）。尽管触及 api 与 lifecycle 两个维度，harness 只把字节交给 libplist 解析并按既有契约消费返回值与释放结果，不依赖新的内部封装；变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被覆盖。harness 无需修改，属于显式 mix（api+lifecycle）阴性。

## Rationale
This commit (Fix leaks and crashes on allocation failure) systematically hardens allocation-failure paths: bplist.c gains a bplist_node_new() wrapper that records the failure, frees the data and returns NULL instead of handing a null node to callers; plist.c rewrites whole-tree freeing as an iterative depth-first walk that needs no extra memory (descend with node_first_child to the deepest child, then node_detach back up), so the free itself cannot fail with OOM and leak the tree; jplist.c and xplist.c get matching checks. The change spans two dimensions at once: the outward error-propagation contract (api: return NULL/negative instead of crashing) and object lifetime / memory reclamation (lifecycle: tree creation and freeing). xplist_fuzzer triggers allocation failures under its memory limit; the selected iterative-free lines in plist.c (444/446/448/451/453/454/455) are executed by the fixed corpus (measured 92-8472 hits). Even though it touches both api and lifecycle, the harness only hands bytes to libplist and consumes return values and frees per the existing contract, not depending on the new internal wrappers; it builds before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit mix (api+lifecycle) negative.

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
 "patch_cov": 1.0
}
```
