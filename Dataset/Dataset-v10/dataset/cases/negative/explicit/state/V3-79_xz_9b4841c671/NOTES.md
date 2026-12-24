# V3-79 — xz @ 9b4841c671e6

- label: **negative** / explicit / type `state` / introduced_by_this_change = None
- change: https://github.com/tukaani-project/xz/commit/9b4841c671e63d49d210f9753cb118515a381f0a (liblzma: Fix optional LZMA end marker detection)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['tests/ossfuzz/fuzz_decode_alone.c'] (target `fuzz_decode_alone`)

## 理由
本次提交把 LZMA 解码器中 eopm_is_valid（下一个 LZMA 符号是否允许为 EOPM 结束标记）从 lzma_decode() 的局部变量提升为 lzma_coder 结构体字段，使该有效性状态在跨调用的流式解码中得以保持；在 reset 时按 uncompressed_size 是否未知来初始化，在产出预期字节后置为 true，遇到 EOPM 符号时据此判定是否 LZMA_DATA_ERROR。固定回放与本地正常 .lzma 输入均命中第 1031 行初始化，未命中第 859 行的状态检查。现有记录只支持初始化可达。

## Rationale
This commit promotes eopm_is_valid (whether the next LZMA symbol may be the EOPM end marker) in the LZMA decoder from a local variable of lzma_decode() to a field of the lzma_coder struct, so the validity state persists across calls in streaming decoding; it is initialised on reset from whether uncompressed_size is unknown, set true after the expected bytes are produced, and consulted on an EOPM symbol to decide LZMA_DATA_ERROR. Both the recorded replay and local normal-input run hit initialization at line 1031 but not the state check at line 859.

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
 "patch_cov": 0.5
}
```
