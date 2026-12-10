# V3-123 — lz4 @ 0b0e3330bcc6

- label: **positive** / explicit / type `lifecycle` / introduced_by_this_change = False
- change: https://github.com/lz4/lz4/commit/0b0e3330bcc62b8582ce6fee3a7465391f7b56c7 (minor frame format clarification)
- origin: real_commit; route: fix_anchored; gt: oss_fuzz_fix
- harness: intree ['ossfuzz/round_trip_fuzzer.c'] (target `round_trip_fuzzer`)
- fix H: https://github.com/lz4/lz4/commit/33b20f24b4d279e9bfae4ea85ac92b01e00fa873

## 理由
M（0b0e3330，2022-07-10，minor frame format clarification）只改了 doc/lz4_Frame_format.md 的两行说明文字，不涉及 harness。lz4 自带的 fuzz harness ossfuzz/round_trip_fuzzer.c 在 M^1 与 M 上都是同一份：它在 LLVMFuzzerTestOneInput 里 `malloc(64*1024-1)` 出 largeDict（作为 six 个 partial-decompress 用例里最后一个“大外部字典”），但退出路径只 free 了 dstPlusLargePrefix、rt 和 producer，从未 free(largeDict)，因此每个输入都泄漏 64KB。以 oss-fuzz 的 ASan 构建回放 M^1 语料时，P（lib(M^1)）和 M（lib(M)）上每个输入都被 LeakSanitizer 判为 direct leak 并以非零码退出——这是一个早于 M 的显式运行期退化（harness 自身的资源生命周期错误，与库每次提交无关）。维护者修复 H（33b20f24，2022-07-11 合入的 PR #1103 fix_fuzzer_leak，其中包含 34f25c3c，fixed direct-leak in round_trip_fuzzer.c, reported by oss-fuzz）补上 `free(largeDict);`，修复后的 harness 对同一语料不再有泄漏崩溃。泄漏是新增 largeDict 时（582f5fe5，2022-06-06）写进 harness 的，introduced=false。

## Rationale
M (0b0e3330, 2022-07-10, 'minor frame format clarification') only edits two lines of doc/lz4_Frame_format.md and does not touch the harness. lz4's in-tree fuzz target ossfuzz/round_trip_fuzzer.c is identical at M^1 and M: LLVMFuzzerTestOneInput mallocs `largeDict` (64*1024-1 bytes, the 'large external dict' of the last partial-decompression case) but the exit path frees only dstPlusLargePrefix, rt and the FUZZ_dataProducer, never largeDict — every iteration leaks 64KB. Replaying the M^1 corpus on the oss-fuzz ASan build, LeakSanitizer reports a direct leak and exits non-zero for every input at both lib(M^1) and lib(M): an explicit runtime degradation that predates M (a harness-side resource-lifetime defect, unrelated to any library commit). The maintainer fix H (33b20f24, the 2022-07-11 mainline merge of PR #1103 fix_fuzzer_leak, containing 34f25c3c, 'fixed direct-leak in round_trip_fuzzer.c', reported by oss-fuzz) adds `free(largeDict);`, and the fixed harness replays the same corpus without crashes. The leak was introduced when largeDict was added (582f5fe5, 2022-06-06), so introduced=false.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok",
  "h(fix) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 2093,
  "crashes_lib_parent": 600,
  "crashes_lib_M": 600,
  "crashes_fixed_harness_lib_M": 0
 },
 "explicit_signal": "runtime_failure_on_replay"
}
```
