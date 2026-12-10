# V3-49 — zstd @ 0c9d297531a9

- label: **negative** / explicit / type `state` / introduced_by_this_change = None
- change: https://github.com/facebook/zstd/commit/0c9d297531a9f15a717ff24604afc0843b3b1427 (decompress: prevent stale literal leaks after output buffer wraps)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['tests/fuzz/stream_decompress.c'] (target `stream_decompress`)

## 理由
本次提交加固 zstd 解压路径上字面量缓冲与外部字典窗口的内部状态：新增 ZSTD_zeroLiteralsBufferPadding()，在每次解码字面量块后把字面量缓冲末尾的填充区清零，使越界预读只会读到 0，而不是上一次解压遗留的字节；并在 ZSTD_checkContinuity() 中新增一条分支，当前缀在环绕后增长、已解码字节数达到窗口大小时收缩外部字典窗口，避免损坏的 offset 别名到目标缓冲、暴露陈旧字面量。改动全部落在 ZSTD_decodeLiteralsBlock / ZSTD_checkContinuity 这类被流式解压直接驱动的内部函数里，涉及跨解压保留的缓冲内容与窗口状态——表面上像是『库改了解压器的内部状态契约、直接驱动解压器的 harness 可能失配』的 state 退化。但 stream_decompress 只是把压缩字节喂给 ZSTD_decompressStream、读取输出，从不检视字面量缓冲或字典窗口的内部字节，也不依赖这些状态的旧语义；变更前后均可编译，固定语料回放无新崩溃，新增的清零代码在多个输入上被调用执行到。harness 无需修改，属于显式 state 阴性。

## Rationale
This commit hardens the internal state of the literals buffer and the external-dictionary window on zstd's decompression path: it adds ZSTD_zeroLiteralsBufferPadding(), which after every literals-block decode zeros the padding past the decompressed literals so that over-reads only read zeros rather than bytes left over from a prior decompression; and it adds a branch in ZSTD_checkContinuity() that shrinks the external-dictionary window once the prefix has grown after a wrap and the decoded size reaches the window size, so corrupt offsets cannot alias the destination and expose stale literals. All the changes live in internal functions (ZSTD_decodeLiteralsBlock / ZSTD_checkContinuity) that streaming decompression drives directly, and they concern buffer contents and window state retained across decompressions, so on the surface this looks like a state degradation where the library changed the decoder's internal-state contract and a harness driving the decoder might mismatch. But stream_decompress only feeds compressed bytes to ZSTD_decompressStream and reads the output; it never inspects the literals buffer or dictionary-window bytes and does not depend on the old semantics of that state. It builds before and after, fixed-corpus replay shows no new crash, and the new zeroing code is executed on several inputs. No harness change is needed: an explicit state negative.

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
 "patch_cov": 0.25
}
```
