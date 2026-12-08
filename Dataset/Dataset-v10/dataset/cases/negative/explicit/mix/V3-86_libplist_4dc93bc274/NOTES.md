# V3-86 — libplist @ 4dc93bc27486

- label: **negative** / explicit / type `mix` ['api', 'state'] / introduced_by_this_change = None
- change: https://github.com/libimobiledevice/libplist/commit/4dc93bc274867b42aa82fc91ee4d5878d23a3f36 (Harden allocation failure handling and size arithmetic)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xplist_fuzzer.cc'] (target `xplist_fuzzer`)

## 理由
本次提交（Harden allocation failure handling and size arithmetic）在 12 个文件里系统性加固两类问题：一是尺寸/容量运算的整数溢出防护（bytearray/ptrarray/hashtable 里在扩容前检查 initial > SIZE_MAX-(PAGE_SIZE-1) 等；xplist.c 的 text_parts_get_content 在累加各段长度前检查 tp->length > SIZE_MAX-1-total_length），二是对外错误传播（给 text_parts_get_content 增加 err/requires_free 出参，各 out-*.c、plist.c 在分配失败时返回明确错误码）。改动同时横跨两个维度：内部尺寸/容量状态的安全运算（state）与对外错误返回契约（api）。所选行位于 text_parts_get_content 的主路径：956（初始化 *err=PLIST_ERR_PARSE）、970（长度累加前的溢出检查）、978（malloc 失败检查），xplist_fuzzer 解析任意含文本内容的 XML plist 时每次都会走到（实测覆盖 4172/4159/4168 次）。尽管触及 api 与 state 两维，harness 只把字节交给 libplist 解析并按既有契约消费返回值，不依赖新出参；变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被覆盖。harness 无需修改，属于显式 mix（api+state）阴性。

## Rationale
This commit (Harden allocation failure handling and size arithmetic) systematically hardens two things across 12 files: integer-overflow guards in size/capacity arithmetic (bytearray/ptrarray/hashtable check initial > SIZE_MAX-(PAGE_SIZE-1) before growing; xplist.c's text_parts_get_content checks tp->length > SIZE_MAX-1-total_length before summing segment lengths), and outward error propagation (text_parts_get_content gains err/requires_free out-parameters, and out-*.c/plist.c return explicit error codes on allocation failure). It spans two dimensions at once: safe internal size/capacity state arithmetic (state) and the outward error-return contract (api). The selected lines are on the main path of text_parts_get_content: 956 (initialize *err=PLIST_ERR_PARSE), 970 (the overflow guard before length accumulation), 978 (the malloc-failure check), which xplist_fuzzer reaches for every XML plist with text content (measured 4172/4159/4168 hits). Even though it touches api and state, the harness only hands bytes to libplist and consumes return values per the existing contract, not depending on the new out-parameters; it builds before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit mix (api+state) negative.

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
