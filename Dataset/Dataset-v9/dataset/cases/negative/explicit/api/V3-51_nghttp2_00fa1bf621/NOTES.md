# V3-51 — nghttp2 @ 00fa1bf6210b

- label: **negative** / explicit / type `api` / introduced_by_this_change = None
- change: https://github.com/nghttp2/nghttp2/commit/00fa1bf6210be56606b287912b562284774f4e59 (Merge pull request #3001 from nghttp2/fix-pointer-arithmetic)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/fuzz_target.cc'] (target `nghttp2_fuzzer`)

## 理由
本次提交重写 nghttp2 内部缓冲 nghttp2_buf 的初始化与扩容：nghttp2_buf_init() 不再把结构清零，而是让 begin/end/pos/last/mark 全部指向一个静态哨兵字节 inibuf（空缓冲的新表示），nghttp2_buf_free() 与 nghttp2_buf_reserve() 据此判断『尚未真正分配』并改用基于偏移的 realloc，以避免对空指针做指针算术。这些都是 session 内部每条缓冲的底层管理，nghttp2_fuzzer 通过 nghttp2_session_mem_recv/send 间接驱动它们。接口签名与空缓冲的可见语义不变，表面上像是『库改了被调用缓冲 API 的内部表示、直接驱动 session 的 harness 可能失配』的 api 退化。但 fuzzer 只把输入喂给会话并读取其输出帧，从不观察 nghttp2_buf 的指针表示；变更前后均可编译，固定语料回放无新崩溃，重写后的 nghttp2_buf_init 在每次建会话缓冲时被执行到。harness 无需修改，属于显式 api 阴性。

## Rationale
This commit rewrites the init and growth of nghttp2's internal nghttp2_buf: nghttp2_buf_init() no longer zeroes the struct but points begin/end/pos/last/mark at a single static sentinel byte inibuf (a new representation of the empty buffer), and nghttp2_buf_free()/nghttp2_buf_reserve() use that to tell 'not yet really allocated' and switch to offset-based realloc so they never do pointer arithmetic on a null begin. These are the low-level management of every buffer inside a session, which nghttp2_fuzzer drives indirectly through nghttp2_session_mem_recv/send. The signatures and the visible semantics of an empty buffer are unchanged, so on the surface it looks like an api degradation where the library changed the internal representation of a called buffer API and a harness driving the session might mismatch. But the fuzzer only feeds input to the session and reads its output frames, never observing nghttp2_buf's pointer representation; it builds before and after, fixed-corpus replay shows no new crash, and the rewritten nghttp2_buf_init runs on every session buffer setup. No harness change is needed: an explicit api negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 136,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
