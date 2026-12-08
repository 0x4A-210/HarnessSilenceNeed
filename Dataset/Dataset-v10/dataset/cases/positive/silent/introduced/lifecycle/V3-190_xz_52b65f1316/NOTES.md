# V3-190 — xz @ 52b65f131648

- label: **positive** / silent / type `lifecycle` / introduced_by_this_change = True
- change: https://github.com/tukaani-project/xz/commit/52b65f131648806254a3566a1dda23df61237c7e (liblzma: Free memory and reset counters if lzma_easy_encoder() fails)
- origin: real_commit; route: head_audit; gt: counterfactual_fix
- harness: intree ['tests/ossfuzz/fuzz_decode_stream.c'] (target `fuzz_decode_stream`)

## 理由
本次提交为 lzma_easy_encoder() 增加了初始化失败时的清理:若 lzma_easy_preset() 因预设非法而失败,则调用 lzma_end(strm) 释放内存并把 strm->total_in/total_out 归零(src/liblzma/common/easy_encoder.c:23-26),以满足其他初始化函数失败时释放内存、重置计数器的一致性契约。OSS-Fuzz 的 xz 目标均为解码器(fuzz_decode_stream/alone/index),fuzz_encode_stream 只调用 lzma_stream_encoder,均不调用 lzma_easy_encoder,因此这段新增的错误清理行在 fuzz 下覆盖率恒为 0。反事实补丁 delta_h 以非法预设 9999 调用一次 lzma_easy_encoder(&es, 9999, LZMA_CHECK_CRC64),lzma_easy_preset 失败后新块被执行(23-26 由 0 变为被覆盖),返回 LZMA_OPTIONS_ERROR、不崩溃、无泄漏。属本次引入、由解码 harness 从不触及编码初始化错误路径导致的隐式 lifecycle 阳性,锚定自写反事实修复。

## Rationale
This commit adds cleanup inside lzma_easy_encoder() when initialisation fails: if lzma_easy_preset() rejects an unsupported preset, it now calls lzma_end(strm) and zeroes strm->total_in/total_out (src/liblzma/common/easy_encoder.c:23-26), matching the contract that other init functions free memory and reset counters on failure. The OSS-Fuzz xz targets are decoders (fuzz_decode_stream/alone/index), and fuzz_encode_stream only calls lzma_stream_encoder; none calls lzma_easy_encoder (grep -> 0), so these new error-cleanup lines have zero coverage under fuzzing. The counterfactual delta_h calls lzma_easy_encoder(&es, 9999, LZMA_CHECK_CRC64) once with an invalid preset; lzma_easy_preset() fails, the new block runs (lines 23-26, 0 -> covered) and returns LZMA_OPTIONS_ERROR with no crash and no leak. A silent lifecycle positive introduced by this change, caused by the decode harness never touching the encoder-init error path; anchored on an authored counterfactual fix.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok",
  "h(fix) x lib(M)": "ok"
 },
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 1249641,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 2,
    "execs": 684121,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": 1426083,
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": 1087648,
    "gap_covered": [
     4
    ]
   },
   {
    "seed": 2,
    "execs": 706108,
    "gap_covered": [
     4
    ]
   }
  ]
 },
 "applies_to_parent": false
}
```
