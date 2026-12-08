# V3-74 — zstd @ eb1c858841e9

- label: **negative** / explicit / type `lifecycle` / introduced_by_this_change = None
- change: https://github.com/facebook/zstd/commit/eb1c858841e9e9846abee359e8130d46ed0243ab (Fix static DCtx allocator initialization and dictionary loading)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['tests/fuzz/stream_decompress.c'] (target `stream_decompress`)

## 理由
本次提交调整解码上下文初始化的内存管理：ZSTD_initDCtx_internal() 新增 ZSTD_customMem 参数，在初始化时直接把 customMem 写入 dctx（而非由各调用方在调用后另行赋值），ZSTD_initStaticDCtx / ZSTD_createDCtx_internal 相应改为传入 customMem。ZSTD_initDCtx_internal 是创建任何解码上下文（静态与动态）都要走的初始化函数，stream_decompress 创建 DStream/DCtx 时必经。这是解码器对象初始化生命周期的内部调整。表面上像是『库改了被调用解码器初始化的内部签名/内存设置、直接驱动它的 harness 可能失配』的 lifecycle 退化。但对外创建/解压接口与行为不变，stream_decompress 只用公开接口创建解码器并喂数据，不依赖 customMem 在何处被赋值；变更前后均可编译，固定语料回放无新崩溃，初始化中写入 customMem 的行被语料执行到。harness 无需修改，属于显式 lifecycle 阴性。

## Rationale
This commit adjusts the memory management of decode-context initialization: ZSTD_initDCtx_internal() gains a ZSTD_customMem parameter and writes customMem into dctx during init (instead of each caller assigning it after the call), and ZSTD_initStaticDCtx / ZSTD_createDCtx_internal are updated to pass customMem. ZSTD_initDCtx_internal is the initialization function every decode-context creation (static and dynamic) goes through, which stream_decompress reaches when creating its DStream/DCtx. This is an internal adjustment of the decoder object's initialization lifecycle. On the surface it looks like a lifecycle degradation where the library changed the internal signature/memory setup of a called decoder initializer and a harness driving it might mismatch. But the public creation/decompression interface and behaviour are unchanged, and stream_decompress only creates the decoder through the public interface and feeds data, not depending on where customMem is assigned; it builds before and after, fixed-corpus replay shows no new crash, and the line writing customMem during init is executed by the corpus. No harness change is needed: an explicit lifecycle negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 16,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
