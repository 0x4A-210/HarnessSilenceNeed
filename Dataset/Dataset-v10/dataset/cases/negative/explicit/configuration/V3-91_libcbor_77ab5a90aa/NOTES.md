# V3-91 — libcbor @ 77ab5a90aa28

- label: **negative** / explicit / type `configuration` / introduced_by_this_change = None
- change: https://github.com/PJK/libcbor/commit/77ab5a90aa284bbd3f2b66918126edb89f92303c (Preallocate definite arrays and maps only as far as the input can hold (#469))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['oss-fuzz/cbor_load_fuzzer.cc'] (target `cbor_load_fuzzer`)

## 理由
本次提交（Preallocate definite arrays and maps only as far as the input can hold，PR #469）引入一个编译期配置上限 CBOR_MAX_UNCHECKED_DECLARED_SIZE（默认 16，经 CMake 选项可调）：对于声明元素数超过该上限的 definite 数组/映射，解码器不再按声明尺寸盲目预分配，而是由新增的 _cbor_builder_preallocation() 计算“输入剩余字节能容纳多少项”，只预分配这部分，并在后续元素到来时逐步扩容；声明尺寸与实际输入不符时会在本该失败的位置失败，同时避免超大的声明尺寸导致内存耗尽。所选行（33-37）正是该函数的上限判定与可预分配量计算（after_header、pending、claimable 的推导与 size<claimable 的截断）。这些行属于一个可配置内存/尺寸上限参数的处理。cbor_load_fuzzer 解析任意 CBOR；只要输入出现声明元素数 >16 的数组/映射头（如 0x98 0x20），decode 就会走到这段按上限截断预分配的逻辑（实测覆盖 4842 次）。harness 只把字节交给 cbor_load 并按既有契约消费结果，不依赖这个新配置；变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被覆盖。harness 无需修改，属于显式 configuration 阴性。

## Rationale
This commit (Preallocate definite arrays and maps only as far as the input can hold, PR #469) introduces a compile-time configuration limit CBOR_MAX_UNCHECKED_DECLARED_SIZE (default 16, adjustable via a CMake option): for a definite array/map declaring more items than that limit, the decoder no longer preallocates blindly up to the declared size; the new _cbor_builder_preallocation() computes how many items the remaining input bytes can hold, preallocates only that many and grows as items arrive, so a declared size that exceeds the actual input fails where it should while avoiding memory exhaustion from huge declared sizes. The selected lines (33-37) are exactly that limit check and the preallocation-amount computation (after_header, pending, claimable and the size<claimable truncation), i.e. handling of a configurable memory/size limit parameter. cbor_load_fuzzer parses arbitrary CBOR; any input with an array/map header declaring more than 16 items (e.g. 0x98 0x20) reaches this capped-preallocation logic (measured 4842 hits). The harness only hands bytes to cbor_load and consumes results per the existing contract, not depending on the new configuration; it builds before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit configuration negative.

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
