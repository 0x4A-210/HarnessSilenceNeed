# V3-26 — lz4 @ 950c1cecda20

- label: **negative** / explicit / type `state` / introduced_by_this_change = None
- change: https://github.com/lz4/lz4/commit/950c1cecda204fdb9b93ec492a1cbe5fcb5d2a76 (Merge pull request #1829 from lz4/stream_clear_table)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['ossfuzz/round_trip_stream_fuzzer.c'] (target `round_trip_stream_fuzzer`)

## 理由
本次提交抽出常量 LZ4_CLEAR_TABLE_THRESHOLD（默认 1 KB，未改动 LZ4_prepareTable 中的 tableType 标记逻辑），并在 LZ4_compress_fast_continue 中新增判断：当无历史字典的新流式上下文（dictSize == 0 && dictCtx == NULL）压缩大于等于该阈值的大块数据时，主动调用 LZ4_prepareTable 清理哈希表。这是对 LZ4_stream_t 复用与重置契约的改动，直接落在 harness 使用的接口上——round_trip_stream_fuzzer 在同一个流上反复调用 LZ4_resetStream_fast()、加载/挂接字典并连续压缩多个块。harness 的复用方式与新逻辑兼容：变更前后都能编译，回放语料的往返校验无新失败，改动的清表代码被执行。harness 仍然充分，属于显式 state 阴性。

## Rationale
This commit factors out LZ4_CLEAR_TABLE_THRESHOLD (1 KB by default, leaving tableType bookkeeping in LZ4_prepareTable unchanged) and updates LZ4_compress_fast_continue() to call LZ4_prepareTable() to clear the hash table when a history-less stream (dictSize == 0 && dictCtx == NULL) compresses a large block (inputSize >= LZ4_CLEAR_TABLE_THRESHOLD). This changes the reuse/reset contract of LZ4_stream_t on interfaces the harness uses: round_trip_stream_fuzzer repeatedly calls LZ4_resetStream_fast() on the same stream, loads/attaches dictionaries and compresses several blocks in a row. The harness's reuse pattern is compatible with the new logic: it builds before and after, the round-trip checks on corpus replay show no new failure, and the changed table-clearing code runs. The harness stays adequate: explicit state negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 5147,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
