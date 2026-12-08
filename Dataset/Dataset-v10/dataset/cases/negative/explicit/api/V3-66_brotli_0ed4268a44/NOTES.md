# V3-66 — brotli @ 0ed4268a4401

- label: **negative** / explicit / type `api` / introduced_by_this_change = None
- change: https://github.com/google/brotli/commit/0ed4268a4401abcb4472096340477cf4af7d1a2b (Detect and report invalid stream earlier.)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['c/fuzz/decode_fuzzer.c'] (target `decode_fuzzer`)

## 理由
本次提交把 brotli 解码内部的块切换辅助函数 DecodeBlockTypeAndLength / DecodeLiteralBlockSwitchInternal 的返回类型从 BROTLI_BOOL 改为 BrotliDecoderErrorCode，使它们在缺输入时返回 NEEDS_MORE_INPUT、格式错误时返回具体错误码（而非笼统的 FALSE），从而更早、更精确地报告非法流；调用方在同一提交内同步适配。这些都在解码器处理块类型/长度的主路径上，decode_fuzzer 解任意 brotli 流（含块切换）时必经。对外 BrotliDecoderDecompress 的接口与成功/失败语义不变，表面上像是『库改了被调用解码内部的返回契约、直接驱动它的 harness 可能失配』的 api 退化。但 decode_fuzzer 只调用公开解码接口、读取输出，从不调用这些内部辅助函数、也不依赖其返回码粒度；变更前后均可编译，固定语料回放无新崩溃，改写后的块类型解码返回路径被语料执行到。harness 无需修改，属于显式 api 阴性。

## Rationale
This commit changes the return type of brotli's internal block-switch helpers DecodeBlockTypeAndLength / DecodeLiteralBlockSwitchInternal from BROTLI_BOOL to BrotliDecoderErrorCode, so they return NEEDS_MORE_INPUT when input is short and specific error codes on format errors (instead of a generic FALSE), reporting invalid streams earlier and more precisely; the callers are adapted within the same commit. All of this is on the decoder's main path for block type/length, which decode_fuzzer reaches when decoding any brotli stream with block switches. The public BrotliDecoderDecompress interface and its success/failure semantics are unchanged, so on the surface it looks like an api degradation where the library changed the return contract of a called decode internal and a harness driving it might mismatch. But decode_fuzzer only calls the public decode interface and reads the output, never calling these internal helpers nor depending on their return-code granularity; it builds before and after, fixed-corpus replay shows no new crash, and the rewritten block-type decode return paths are executed by the corpus. No harness change is needed: an explicit api negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 59,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
