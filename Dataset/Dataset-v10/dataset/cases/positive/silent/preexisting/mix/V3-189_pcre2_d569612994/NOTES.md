# V3-189 — pcre2 @ d569612994d8

- label: **positive** / silent / type `mix` input_format (serialized binary wire format via pcre2_serialize_encode/decode) + lifecycle (ownership release of the serialized buffer via pcre2_serialize_free) / introduced_by_this_change = False
- change: https://github.com/PCRE2Project/pcre2/commit/d569612994d8e44eddef1d88a4640355e2f68c30 (pcre2_substitute: runtime assertion that a match ends within the subject)
- origin: real_commit; route: head_audit; gt: counterfactual_fix
- harness: intree ['src/pcre2_fuzzsupport.c'] (target `pcre2_fuzzer`)

## 理由
pcre2 提供 pcre2_serialize_encode()/decode() 把已编译模式与字节流(序列化二进制线格式)互相转换,pcre2_serialize_free() 负责释放 encode 分配的缓冲(所有权生命周期)。encode 入口初始化位于 src/pcre2_serialize.c:73-77,free 的 NULL 守卫位于 302。二者均早于本次 M(d5696129 只改 pcre2_substitute.c),故缺口为既有(preexisting)。OSS-Fuzz 的 pcre2_fuzzsupport.c 只在内存中编译/匹配,从不调用 pcre2_serialize_*,因此这些行在 fuzz 下覆盖率恒为 0——同时缺失 input_format(序列化二进制格式)与 lifecycle(序列化缓冲的释放)两个维度。反事实补丁 delta_h 对成功编译的模式调用一次 pcre2_serialize_encode 序列化,再调用 pcre2_serialize_free 释放;encode 入口 73-77 与 free 守卫 302 随之执行(由 0 变为被覆盖),不崩溃。属隐式 mix 阳性(输入格式 + 生命周期),锚定自写反事实修复。

## Rationale
pcre2 serialises compiled patterns to and from a byte stream via pcre2_serialize_encode()/decode(), and pcre2_serialize_free() releases the buffer allocated by encode (ownership lifecycle). The encode entry initialisers are src/pcre2_serialize.c:73-77 and free's NULL guard is :302. Both predate M (d5696129 only edits pcre2_substitute.c), so the gap is preexisting. The OSS-Fuzz pcre2_fuzzsupport.c compiles/matches only in memory and never calls pcre2_serialize_*, so these lines have zero coverage under fuzzing, missing both the input_format dimension (serialized binary format) and the lifecycle dimension (releasing the serialized buffer). The counterfactual delta_h serialises a successfully compiled pattern with pcre2_serialize_encode and then calls pcre2_serialize_free on the result; encode entry 73-77 and free guard 302 execute (0 -> covered), without crash. A silent mix positive (input_format + lifecycle) anchored on an authored counterfactual fix.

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
    "execs": 949498,
    "gap_covered": [
     0,
     0
    ]
   },
   {
    "seed": 2,
    "execs": 983088,
    "gap_covered": [
     0,
     0
    ]
   },
   {
    "seed": 3,
    "execs": 997846,
    "gap_covered": [
     0,
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": 881658,
    "gap_covered": [
     4,
     1
    ]
   },
   {
    "seed": 2,
    "execs": 930645,
    "gap_covered": [
     4,
     1
    ]
   }
  ]
 },
 "fuzz_Mparent_replay": {
  "without_fix": [
   {
    "seed": 1,
    "execs": "n/a (replay)",
    "gap_covered": [
     0,
     0
    ]
   },
   {
    "seed": 2,
    "execs": "n/a (replay)",
    "gap_covered": [
     0,
     0
    ]
   },
   {
    "seed": 3,
    "execs": "n/a (replay)",
    "gap_covered": [
     0,
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": "n/a (replay)",
    "gap_covered": [
     4,
     1
    ]
   },
   {
    "seed": 2,
    "execs": "n/a (replay)",
    "gap_covered": [
     4,
     1
    ]
   }
  ]
 },
 "applies_to_parent": true
}
```
