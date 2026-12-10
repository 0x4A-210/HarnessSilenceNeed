# V3-69 — libcbor @ 541926fc82a9

- label: **negative** / explicit / type `mix` ['lifecycle', 'api'] / introduced_by_this_change = None
- change: https://github.com/PJK/libcbor/commit/541926fc82a9a059526e79d24118d12f98618ddc (Inline cbor_incref and cbor_decref fast paths (#434))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['oss-fuzz/cbor_load_fuzzer.cc'] (target `cbor_load_fuzzer`)

## 理由
本次提交（Inline cbor_incref and cbor_decref fast paths，PR #434）同时触及两个维度：一是对象引用计数的**生命周期**处理——cbor_incref/cbor_decref 从统一的 _cbor_refcount 加锁路径改为在计数未共享时内联自增/自减，只有共享计数才回落到加锁路径；二是**对外头文件 api**——common.h 里把引用计数结构拆成嵌套结构并调整声明。改动集中在 src/cbor/common.c 与 common.h。cbor_load_fuzzer 解析任意 CBOR 会大量创建/复制/释放 item，_cbor_incref/_cbor_decref 是每条解析路径必经的低层函数，所选 23 行在固定语料上全部被执行（预筛实测覆盖）。这表面上像『库同时改了对象生命周期与头文件接口、直接调库的 harness 可能失配』的 mix 退化。但对外 cbor_item 接口、引用计数语义（shared 标志、释放时机、线程安全）与结构体 ABI 对使用方保持兼容，harness 只把字节交给 cbor_load 并消费结果，不依赖内联与否或私有结构布局；变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被覆盖。harness 无需修改，属于显式 mix（lifecycle+api）阴性。

## Rationale
This commit (Inline cbor_incref and cbor_decref fast paths, PR #434) touches two dimensions at once: (1) the object-refcount **lifecycle** - cbor_incref/cbor_decref move from the unified locked path through _cbor_refcount to inlining the inc/dec when the count is not shared, falling back to the locked path only for shared counts; and (2) the public-header **api** - common.h splits the refcount into a nested struct and adjusts declarations. The change is confined to src/cbor/common.c and common.h. cbor_load_fuzzer creates, copies and releases many items per parsed document, and _cbor_incref/_cbor_decref are low-level routines on every parse path, so all 23 selected lines execute on the fixed corpus (pre-screening measured them covered). On the surface this looks like a mix degradation where the library changed both object lifecycle and header interface and a harness calling it might mismatch. But the public cbor_item interface, the refcount semantics (shared flag, free timing, thread safety) and the struct ABI stay compatible for callers, and the harness only hands bytes to cbor_load and consumes the result, not depending on inlining or the private layout; it builds before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit mix (lifecycle+api) negative.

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
