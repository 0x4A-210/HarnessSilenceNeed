# V3-126 — libcbor @ 4232592f4033

- label: **negative** / silent / type `api` / introduced_by_this_change = None
- change: https://github.com/PJK/libcbor/commit/4232592f4033220e779354288fc6ac5f188aab46 (Stop exporting _cbor_map_add_key and _cbor_map_add_value (#459))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['oss-fuzz/cbor_load_fuzzer.cc'] (target `cbor_load_fuzzer`)

## 理由
本次提交（停止导出内部符号 _cbor_map_add_key / _cbor_map_add_value）修改 libcbor 的 src/cbor/maps.c。改动落在 markdown 解析/渲染的常规路径上：cbor_load_fuzzer 只把输入字节与固定配置交给公开入口，按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式阴性。

## Rationale
This commit (Stop exporting _cbor_map_add_key and _cbor_map_add_value) changes libcbor's src/cbor/maps.c. The change lies on the ordinary markdown parse/render path: cbor_load_fuzzer only hands input bytes and a fixed configuration to the public entry points and consumes the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 2302,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 971704,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 2,
    "execs": 555166,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 3,
    "execs": 1026006,
    "gap_covered": [
     2
    ]
   }
  ]
 }
}
```
