# V3-188 — pcre2 @ 45e52d60a5f8

- label: **positive** / silent / type `input_format` / introduced_by_this_change = False
- change: https://github.com/PCRE2Project/pcre2/commit/45e52d60a5f81950904e91b698aad826d9e84587 (pcre2_substitute: remove two completely unused writes to match_data->leftchar)
- origin: real_commit; route: head_audit; gt: counterfactual_fix
- harness: intree ['src/pcre2_fuzzsupport.c'] (target `pcre2_fuzzer`)

## 理由
pcre2_pattern_convert() 用于把另一种模式语法(POSIX-BASIC/GLOB 等)转换成正则表达式,其入口初始化位于 src/pcre2_convert.c:1195-1200(null_str、dummy_buffer、use_buffer、use_length、utf、pattype)。该接口早于本次 M(45e52d60 为 pcre2_substitute 清理,不触及 pcre2_convert.c),故缺口为既有(preexisting)。OSS-Fuzz 的 pcre2_fuzzsupport.c 直接把原始输入当 PCRE2 模式编译,从不调用 pcre2_pattern_convert,因此这六行在 fuzz 下覆盖率恒为 0,属 input_format 维度缺失(另一种模式语法的解析/转换未被测试)。反事实补丁 delta_h 以 PCRE2_CONVERT_POSIX_BASIC 对同一段模式字节调用一次 pcre2_pattern_convert 并释放结果缓冲;每次调用都会执行 1195-1200 的入口初始化(由 0 变为被覆盖),且不影响编译/匹配路径、不崩溃。属隐式 input_format 阳性,锚定自写反事实修复。

## Rationale
pcre2_pattern_convert() converts an alternative pattern syntax (POSIX-BASIC / GLOB / ...) into a regular expression; its entry initialisers are src/pcre2_convert.c:1195-1200 (null_str, dummy_buffer, use_buffer, use_length, utf, pattype). It predates M (45e52d60 is a pcre2_substitute cleanup and does not touch pcre2_convert.c), so the gap is preexisting. The OSS-Fuzz pcre2_fuzzsupport.c compiles the raw input directly as a PCRE2 pattern and never calls pcre2_pattern_convert, so these six lines have zero coverage under fuzzing: an input_format-dimension hole (the parsing/conversion of an alternative pattern syntax is untested). The counterfactual delta_h calls pcre2_pattern_convert once with PCRE2_CONVERT_POSIX_BASIC on the same pattern bytes and frees any result buffer; every call executes the 1195-1200 entry initialisers (0 -> covered), does not affect the compile/match path, and does not crash. A silent input_format positive anchored on an authored counterfactual fix.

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
    "execs": 929003,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 2,
    "execs": 1007720,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": 939897,
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": 970628,
    "gap_covered": [
     6
    ]
   },
   {
    "seed": 2,
    "execs": 954848,
    "gap_covered": [
     6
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
     0
    ]
   },
   {
    "seed": 2,
    "execs": "n/a (replay)",
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": "n/a (replay)",
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": "n/a (replay)",
    "gap_covered": [
     6
    ]
   },
   {
    "seed": 2,
    "execs": "n/a (replay)",
    "gap_covered": [
     6
    ]
   }
  ]
 },
 "applies_to_parent": true
}
```
