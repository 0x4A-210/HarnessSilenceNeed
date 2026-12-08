# V3-88 — libcbor @ 2824966b409a

- label: **negative** / explicit / type `mix` ['api', 'state'] / introduced_by_this_change = None
- change: https://github.com/PJK/libcbor/commit/2824966b409a065df6490966334a2c09beb1b104 (Don't fail on malloc(0) returning NULL when building zero-size definite maps/arrays (#437))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['oss-fuzz/cbor_load_fuzzer.cc'] (target `cbor_load_fuzzer`)

## 理由
本次提交（Don't fail on malloc(0) returning NULL when building zero-size definite maps/arrays，PR #437）修正一个可移植性缺陷：C 标准允许 malloc(0) 返回 NULL，旧代码把它当作分配失败，导致零长度 definite 数组/映射构建失败。改动给 cbor_new_definite_array/_map 加了“size==0 时不分配、data 保持 NULL 且后续不解引用”的路径，并把 bytestrings/common/builder_callbacks 的分配检查统一为 _CBOR_DEPENDENT_NOTNULL 等宏。它同时横跨两个维度：对外分配/构建契约（api：malloc(0) 不再被误判为失败）与零尺寸边界的内存状态（state：data=NULL 且 size==0 时不解引用）。所选行位于 cbor_new_definite_array：108（data=NULL）、109（if size>0）、110（_cbor_alloc_multiple）、111（失败检查），cbor_load_fuzzer 解析任意含 definite 数组的 CBOR 都会走到（实测覆盖 6632~8108 次）。尽管触及 api 与 state，harness 只把字节交给 cbor_load 并按既有契约消费结果，不依赖这些内部宏；变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被覆盖。harness 无需修改，属于显式 mix（api+state）阴性。

## Rationale
This commit (Don't fail on malloc(0) returning NULL when building zero-size definite maps/arrays, PR #437) fixes a portability bug: C allows malloc(0) to return NULL, and the old code treated that as allocation failure so zero-length definite arrays/maps could not be built. The change gives cbor_new_definite_array/_map a path that, when size==0, does not allocate, keeps data NULL and never dereferences it, and unifies allocation checks in bytestrings/common/builder_callbacks behind _CBOR_DEPENDENT_NOTNULL. It spans two dimensions: the outward allocation/build contract (api: malloc(0) is no longer misreported as failure) and the zero-size memory state (state: data stays NULL and is not dereferenced while size==0). The selected lines are in cbor_new_definite_array: 108 (data=NULL), 109 (if size>0), 110 (_cbor_alloc_multiple), 111 (failure check), which cbor_load_fuzzer reaches for any CBOR with a definite array (measured 6632-8108 hits). Even though it touches api and state, the harness only hands bytes to cbor_load and consumes results per the existing contract, not depending on the internal macros; it builds before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit mix (api+state) negative.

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
 "patch_cov": 1.0
}
```
