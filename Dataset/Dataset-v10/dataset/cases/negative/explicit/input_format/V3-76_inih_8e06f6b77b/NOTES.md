# V3-76 — inih @ 8e06f6b77b5d

- label: **negative** / explicit / type `input_format` / introduced_by_this_change = None
- change: https://github.com/benhoyt/inih/commit/8e06f6b77b5d4471bdc6d85ada81b67d37354a5c (Bug Fix: OOB Read in ini_parse_stream() (#206))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: oss ['projects/inih/inihfuzz.c', 'projects/inih/build.sh'] (target `inihfuzz`)

## 理由
本次提交修复 ini_parse_stream() 读取一行时的越界读：原先直接用 abyss[strlen(abyss)-1] 判断行尾换行，当 abyss 为空串时 strlen-1 会回绕造成 OOB；现在先取 abyss_len=strlen(abyss) 再判 abyss_len>0。ini_parse_stream 是 INI 解析的核心逐行循环，inihfuzz 解析任意字节流时必经。表面上像是『库改了对输入行的解析/边界处理方式、直接喂字节的 harness 可能失配』的 input_format 退化。但解析结果与回调契约不变（仅修了空行边角 OOB），inihfuzz 只把字节交给 ini_parse 并消费结果，不依赖该边界判定细节；变更前后均可编译，固定语料回放无新崩溃，新增的 abyss_len 判定行被语料执行到。harness 无需修改，属于显式 input_format 阴性。

## Rationale
This commit fixes an out-of-bounds read while reading a line in ini_parse_stream(): it previously tested the trailing newline with abyss[strlen(abyss)-1], which underflows to an OOB read when abyss is the empty string; it now computes abyss_len=strlen(abyss) and checks abyss_len>0 first. ini_parse_stream is the core per-line loop of INI parsing, which inihfuzz reaches for any byte stream. On the surface it looks like an input_format degradation where the library changed how it parses/bounds the input lines and a harness feeding bytes might mismatch. But the parse result and handler contract are unchanged (only the empty-line corner-case OOB is fixed), and inihfuzz only hands bytes to ini_parse and consumes the result, not depending on this bound-check detail; it builds before and after, fixed-corpus replay shows no new crash, and the new abyss_len guard lines are executed by the corpus. No harness change is needed: an explicit input_format negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 12,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 97508047,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 2,
    "execs": 105919907,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 3,
    "execs": 104186508,
    "gap_covered": [
     2
    ]
   }
  ]
 }
}
```
