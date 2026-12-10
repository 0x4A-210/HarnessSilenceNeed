# V3-94 — zstd @ 24a1aff1553a

- label: **negative** / silent / type `input_format` / introduced_by_this_change = None
- change: https://github.com/facebook/zstd/commit/24a1aff1553a3cc1a886c5210734c5d4a0fec839 (decompress: complete empty-block validation and tracing)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['tests/fuzz/stream_decompress.c'] (target `stream_decompress`)

## 理由
本次提交（decompress: complete empty-block validation and tracing）补全对空块的处理与追踪：在流式解码的空块快捷路径上，若块类型不是 bt_raw 则用 RETURN_ERROR_IF 报 corruption_detected（只有 raw 块允许空 payload）；对不带校验和的空末块补上缺失的 ZSTD_DCtx_trace_end 事件；并让 frame header 在 bufferless/buffered 流式追踪里只计数一次（streaming 路径记 zds->processedCSize = zds->lhSize）。改动属于 zstd 帧格式的块级合法性校验与状态追踪。stream_decompress harness 把任意字节作为 zstd 流逐块喂给 ZSTD_decompressStream；固定种子语料未覆盖这些空块分支，故默认覆盖为 0；随机 fuzz 能构造空块（块头声明 cBlockSize=0）从而走到这段校验（预筛实测 100s 内 1349/1364/2297 分别命中 708/8/752 次），属于隐式 input_format 退化。harness 无需修改，属于 silent input_format 阴性。

## Rationale
This commit (decompress: complete empty-block validation and tracing) completes handling/tracing of empty blocks: on the streaming empty-block shortcut it returns corruption_detected via RETURN_ERROR_IF when the block type is not bt_raw (only raw blocks may have an empty payload); it emits the missing ZSTD_DCtx_trace_end event for an empty last raw block without a checksum; and it counts the frame header exactly once in bufferless/buffered streaming traces (streaming sets zds->processedCSize = zds->lhSize). The change is block-level validation and state tracing of the zstd frame format. The stream_decompress harness feeds arbitrary bytes block by block to ZSTD_decompressStream; the fixed seed corpus does not cover these empty-block branches, so default coverage is 0, while random fuzzing can construct an empty block (a block header declaring cBlockSize=0) and reach this validation (pre-screening hit lines 1349/1364/2297 708/8/752 times within 100 s) - a silent input_format degradation. No harness change is needed: a silent input_format negative.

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
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 27916113,
    "gap_covered": [
     3
    ]
   },
   {
    "seed": 2,
    "execs": 28258718,
    "gap_covered": [
     3
    ]
   },
   {
    "seed": 3,
    "execs": 27777656,
    "gap_covered": [
     3
    ]
   }
  ]
 }
}
```
