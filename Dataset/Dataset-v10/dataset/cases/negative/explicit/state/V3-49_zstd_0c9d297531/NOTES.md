# V3-49 — zstd @ 0c9d297531a9

- label: **negative** / explicit / type `state` / introduced_by_this_change = None
- change: https://github.com/facebook/zstd/commit/0c9d297531a9f15a717ff24604afc0843b3b1427 (decompress: prevent stale literal leaks after output buffer wraps)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['tests/fuzz/stream_decompress.c'] (target `stream_decompress`)

## 理由
本次提交加固 zstd 解压路径上字面量缓冲与外部字典窗口的内部状态：新增 ZSTD_zeroLiteralsBufferPadding()，在每次解码字面量块后把字面量缓冲末尾的填充区清零，使越界预读只会读到 0，而不是上一次解压遗留的字节；并在 ZSTD_checkContinuity() 中新增一条分支，当前缀在环绕后增长、已解码字节数达到窗口大小时收缩外部字典窗口，避免损坏的 offset 别名到目标缓冲、暴露陈旧字面量。固定回放和本地正常输入均命中第 308 行的辅助函数调用，未命中第 136 行的清零语句。尚无证据证明旧 harness 执行了实际清零。

## Rationale
This commit hardens the internal state of the literals buffer and the external-dictionary window on zstd's decompression path: it adds ZSTD_zeroLiteralsBufferPadding(), which after every literals-block decode zeros the padding past the decompressed literals so that over-reads only read zeros rather than bytes left over from a prior decompression; and it adds a branch in ZSTD_checkContinuity() that shrinks the external-dictionary window once the prefix has grown after a wrap and the decoded size reaches the window size, so corrupt offsets cannot alias the destination and expose stale literals. Both the recorded replay and local normal-input run hit the helper call at line 308 but not the clearing statement at line 136.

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
