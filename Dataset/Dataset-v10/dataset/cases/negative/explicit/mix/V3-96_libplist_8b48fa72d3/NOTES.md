# V3-96 — libplist @ 8b48fa72d359

- label: **negative** / explicit / type `mix` ['api', 'state'] / introduced_by_this_change = None
- change: https://github.com/libimobiledevice/libplist/commit/8b48fa72d359de89215f50cbf6ac8c77ae5de9b4 (ptrarray: Handle realloc() failure in ptr_array_insert())
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xplist_fuzzer.cc'] (target `xplist_fuzzer`)

## 理由
本次提交（ptrarray: Handle realloc() failure in ptr_array_insert()）为指针数组插入路径补上失败处理：ptr_array_insert() 在入口检查 pa/pa->pdata 是否为空（空则返回 -1），在 realloc 扩容失败时返回 -1（不再把 NULL 当作新数组），成功插入后返回 0；同时 bplist.c、plist.c、以及 hashtable 的调用点都改为检查 ptr_array_add() 的返回值，失败时置 PLIST_ERR_NO_MEM 并向上传播。改动同时横跨两个维度：容器状态（state：容量/len/pdata 的一致性）与对外错误返回契约（api：插入失败以错误码上报而非静默）。所选行位于 ptr_array_insert 主路径：45（入口 NULL 检查）、49（realloc 失败返回）、62（成功后返回 0），xplist_fuzzer 解析 XML plist 时每次构建容器节点都会调用 ptr_array_add→ptr_array_insert（实测覆盖 4000/31/4000 次）。尽管触及 api 与 state，harness 只把字节交给 plist_from_xml 并按既有契约消费返回值，不依赖内部容器的具体实现；变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被覆盖。harness 无需修改，属于显式 mix（api+state）阴性。

## Rationale
This commit (ptrarray: Handle realloc() failure in ptr_array_insert()) adds failure handling to the pointer-array insertion path: ptr_array_insert() checks pa/pa->pdata for NULL up front (return -1), returns -1 when the realloc growth fails (instead of treating NULL as a new array), and returns 0 after a successful insert; the call sites in bplist.c, plist.c and the hashtable now check ptr_array_add()'s return value and set PLIST_ERR_NO_MEM on failure, propagating it upward. It spans two dimensions: container state (state: consistency of capacity/len/pdata) and the outward error-return contract (api: an insertion failure is reported as an error code rather than silently ignored). The selected lines are on the ptr_array_insert main path: 45 (entry NULL check), 49 (realloc-failure return), 62 (success return 0); xplist_fuzzer calls ptr_array_add->ptr_array_insert for every container node built while parsing an XML plist (measured 4000/31/4000 hits). Even though it touches api and state, the harness only hands bytes to plist_from_xml and consumes return values per the existing contract, not depending on the internal container; it builds before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit mix (api+state) negative.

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
