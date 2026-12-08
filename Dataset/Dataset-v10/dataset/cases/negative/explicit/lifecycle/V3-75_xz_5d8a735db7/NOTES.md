# V3-75 — xz @ 5d8a735db761

- label: **negative** / explicit / type `lifecycle` / introduced_by_this_change = None
- change: https://github.com/tukaani-project/xz/commit/5d8a735db7614599a7cd527af739c6e59370e3aa (liblzma: Initialize total_in and total_out even if an error occurs)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['tests/ossfuzz/fuzz_decode_alone.c'] (target `fuzz_decode_alone`)

## 理由
本次提交把 lzma_strm_init() 里 strm->total_in / total_out 的清零提前到函数开头（在分配内部结构之前），使得即便初始化中途出错，API 文档承诺的『这两个计数会被初始化』也成立（旧版仅在成功末尾清零）。lzma_strm_init 是建立任何 lzma_stream 编解码会话都要走的初始化函数，fuzz_decode_alone 建立 .lzma 解码会话时必经。这是编解码器会话初始化的内部收尾/状态清零时机调整。表面上像是『库改了被调用初始化 API 的状态设置生命周期、直接驱动它的 harness 可能失配』的 lifecycle 退化。但 total_in/out 的可见语义不变，fuzz_decode_alone 只建立解码器、喂字节、读输出，不读这些计数也不依赖其清零时机；变更前后均可编译，固定语料回放无新崩溃，提前清零的两行被语料执行到。harness 无需修改，属于显式 lifecycle 阴性。

## Rationale
This commit moves the zeroing of strm->total_in / total_out in lzma_strm_init() to the start of the function (before allocating internal structures), so the API-documented promise that these counters are initialised holds even when initialisation errors midway (the old version zeroed them only at the successful end). lzma_strm_init is the initialization function every lzma_stream coding session goes through, which fuzz_decode_alone reaches when setting up a .lzma decode session. This is a timing adjustment of the coder session's initialization/state-zeroing. On the surface it looks like a lifecycle degradation where the library changed the state-setup lifecycle of a called init API and a harness driving it might mismatch. But the visible semantics of total_in/out are unchanged, and fuzz_decode_alone only sets up the decoder, feeds bytes and reads output, never reading these counters nor depending on when they are zeroed; it builds before and after, fixed-corpus replay shows no new crash, and the two early-zeroing lines are executed by the corpus. No harness change is needed: an explicit lifecycle negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 8,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
