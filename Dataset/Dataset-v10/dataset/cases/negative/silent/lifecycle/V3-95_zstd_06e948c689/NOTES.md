# V3-95 — zstd @ 06e948c68998

- label: **negative** / silent / type `lifecycle` / introduced_by_this_change = None
- change: https://github.com/facebook/zstd/commit/06e948c6899877d299d4271fd79ec210cd60951d (decompress: preserve history after zero-byte output)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['tests/fuzz/stream_decompress.c'] (target `stream_decompress`)

## 理由
本次提交（decompress: preserve history after zero-byte output）修正解压历史端点 previousDstEnd 的维护时机：此前零容量解码虽跳过连续性更新，却仍改动 previousDstEnd，导致后续 match 引用到并不存在的历史；改动后只有在真正产出（或插入）了字节时，才把 previousDstEnd 推进到 dst+rSize（代码为 `if (rSize != 0) dctx->previousDstEnd = (char*)dst + rSize;`），零字节输出时保持历史端点不变、dst 可为 NULL。改动属于解压历史缓冲这一对象状态的生命周期正确性维护。stream_decompress harness 把任意字节作为 zstd 流逐块喂入；固定种子语料未覆盖“零字节输出/空帧后再有 match”这条路径，故默认覆盖为 0；随机 fuzz 能构造空块或零容量输出从而走到这段历史端点维护（预筛实测 100s 内 1399/1400 分别命中 889/789 次），属于隐式 lifecycle 退化。harness 无需修改，属于 silent lifecycle 阴性。

## Rationale
This commit (decompress: preserve history after zero-byte output) fixes when the decompression history endpoint previousDstEnd is advanced: previously a zero-capacity decode skipped continuity updates yet still changed previousDstEnd, so later matches could reference nonexistent history; now previousDstEnd is moved to dst+rSize only after bytes are actually produced or inserted (`if (rSize != 0) dctx->previousDstEnd = (char*)dst + rSize;`), and a zero-byte output leaves the history endpoint untouched with dst possibly NULL. The change is lifecycle-correctness maintenance of the decompression history buffer. The stream_decompress harness feeds arbitrary bytes block by block to ZSTD_decompressStream; the fixed seed corpus does not cover the zero-byte-output/empty-frame-then-match path, so default coverage is 0, while random fuzzing can construct an empty block or zero-capacity output and reach this history-endpoint handling (pre-screening hit lines 1399/1400 889/789 times within 100 s) - a silent lifecycle degradation. No harness change is needed: a silent lifecycle negative.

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
    "execs": 24981023,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 2,
    "execs": 25340116,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 3,
    "execs": 30104077,
    "gap_covered": [
     2
    ]
   }
  ]
 }
}
```
