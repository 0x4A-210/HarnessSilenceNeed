# V3-142 — libcbor @ 87eb753be456

- label: **negative** / silent / type `api` / introduced_by_this_change = None
- change: https://github.com/PJK/libcbor/commit/87eb753be456ec72fa6f54c9f26b81db1ade8a1e (Saturate cbor_encode_half to infinity for out-of-range values (#439))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['oss-fuzz/cbor_load_fuzzer.cc'] (target `cbor_load_fuzzer`)

## 理由
本次提交（Saturate cbor_encode_half to infinity for out-of-range values #439）修复半精度浮点编码：当 double 值超出 half 精度能表示的最大值（logical_exp>15，即大于 65504）时，旧代码会把指数位溢出到 5 位指数域，破坏符号与尾数、静默产生错误数值；新代码在 encoding.c:180 增加 `else if (logical_exp > 15)` 分支，把这类超范围值饱和为无穷大。这属于 cbor_encode_half() 公开 API 的编码结果语义修复（api）：超范围 half 现在编码为 infinity 而非错误数值；输入语法本身未变。cbor_load_fuzzer 解析任意 CBOR 后都会 cbor_serialize_alloc 回编码（round-trip），因此含最大值/大浮点的输入会走到 180 行的条件判断（固定语料回放命中 49 次，随机 fuzz 三个 seed 分别命中 114/1817/210 次）。harness 只把字节交给 cbor_load 并重新序列化比对，不依赖内部指数运算；变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被覆盖。harness 无需修改，属于隐式 api 阴性。

## Rationale
This commit (Saturate cbor_encode_half to infinity for out-of-range values, #439) fixes half-precision float encoding: when a double exceeds the largest value half precision can represent (logical_exp>15, i.e. >65504), the old code let the exponent bits overflow the 5-bit exponent field, corrupting the sign and mantissa and silently producing a wrong value; the new code adds an `else if (logical_exp > 15)` branch at encoding.c:180 that saturates such out-of-range values to infinity. This is a semantic fix to the public API cbor_encode_half() (api): out-of-range halves now encode as infinity instead of a wrong value, while the accepted input format itself is unchanged. cbor_load_fuzzer re-encodes every parsed CBOR via cbor_serialize_alloc (round trip), so inputs containing max-value/large floats reach the line 180 condition (fixed-corpus replay 49 hits; fuzz seeds 114/1817/210 hits). The harness only hands bytes to cbor_load and compares the re-serialized output, not depending on the internal exponent arithmetic; it builds before and after, fixed-corpus replay shows no new crash, and the changed line is covered. No harness change is needed: a silent api negative.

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
    "execs": 1035949,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 774863,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 877831,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```