# V3-111 — lz4 @ 4f78fe8e1001

- label: **negative** / silent / type `mix` ['api', 'state'] / introduced_by_this_change = None
- change: https://github.com/lz4/lz4/commit/4f78fe8e100103214f2f1a8e51dd6e0ab648d5d5 (lz4: LZ4_decompress_incomplete() decodes the beginning of a block, before the rest is available)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['ossfuzz/round_trip_stream_fuzzer.c'] (target `round_trip_stream_fuzzer`)

## 理由
本次提交（LZ4_decompress_incomplete 只解码块开头、其余部分尚不可用时也能返回）修改 lz4 的 lib/lz4.c。改动落在压缩/解压往返的常规路径上：round_trip_stream_fuzzer 只把输入字节与固定配置交给公开入口，按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式阴性。

## Rationale
This commit (LZ4_decompress_incomplete decodes the beginning of a block, before the rest is available) changes lz4's lib/lz4.c. The change lies on the ordinary compress/decompress round-trip path: round_trip_stream_fuzzer only hands input bytes and a fixed configuration to the public entry points and consumes the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 4743,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 1561357,
    "gap_covered": [
     4
    ]
   },
   {
    "seed": 2,
    "execs": 1557152,
    "gap_covered": [
     4
    ]
   },
   {
    "seed": 3,
    "execs": 1478498,
    "gap_covered": [
     4
    ]
   }
  ]
 }
}
```
