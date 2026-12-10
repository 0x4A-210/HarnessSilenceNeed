# V3-79 — xz @ 9b4841c671e6

- label: **negative** / explicit / type `state` / introduced_by_this_change = None
- change: https://github.com/tukaani-project/xz/commit/9b4841c671e63d49d210f9753cb118515a381f0a (liblzma: Fix optional LZMA end marker detection)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['tests/ossfuzz/fuzz_decode_alone.c'] (target `fuzz_decode_alone`)

## 理由
本次提交把 LZMA 解码器中 eopm_is_valid（下一个 LZMA 符号是否允许为 EOPM 结束标记）从 lzma_decode() 的局部变量提升为 lzma_coder 结构体字段，使该有效性状态在跨调用的流式解码中得以保持；在 reset 时按 uncompressed_size 是否未知来初始化，在产出预期字节后置为 true，遇到 EOPM 符号时据此判定是否 LZMA_DATA_ERROR。这是 LZMA 解码器跨调用维护的内部状态。fuzz_decode_alone 解 .lzma（LZMA1 alone 格式，常以 EOPM 结束）时每次都走 lzma_decode，故这些行必经。表面上像是『库改了解码器内部状态契约、直接驱动它的 harness 可能失配』的 state 退化。但对合法/非法 .lzma 的解码结果与错误码不变（只是把同一状态换了存放位置），fuzz_decode_alone 只喂字节、读输出/错误，不读该内部状态；变更前后均可编译，固定语料回放无新崩溃，eopm_is_valid 的初始化与判定行被语料执行到。harness 无需修改，属于显式 state 阴性。

## Rationale
This commit promotes eopm_is_valid (whether the next LZMA symbol may be the EOPM end marker) in the LZMA decoder from a local variable of lzma_decode() to a field of the lzma_coder struct, so the validity state persists across calls in streaming decoding; it is initialised on reset from whether uncompressed_size is unknown, set true after the expected bytes are produced, and consulted on an EOPM symbol to decide LZMA_DATA_ERROR. This is internal state the LZMA decoder maintains across calls. fuzz_decode_alone decodes .lzma (LZMA1 alone format, commonly terminated by EOPM) and runs lzma_decode every time, so these lines are always reached. On the surface it looks like a state degradation where the library changed the decoder's internal-state contract and a harness driving it might mismatch. But the decode result and error code for valid/invalid .lzma are unchanged (the same state just lives elsewhere), and fuzz_decode_alone only feeds bytes and reads output/error, never reading this internal state; it builds before and after, fixed-corpus replay shows no new crash, and the eopm_is_valid init and check lines are executed by the corpus. No harness change is needed: an explicit state negative.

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
