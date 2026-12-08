# V3-63 — libxml2 @ 77e50422b70a

- label: **negative** / explicit / type `input_format` / introduced_by_this_change = None
- change: https://github.com/GNOME/libxml2/commit/77e50422b70a618dd884973f09516032cc5464b1 (uri: Fix dot-segment removal for absolute paths in xmlNormalizePath)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xml.c'] (target `xml`)

## 理由
本次提交修正 xmlNormalizePath() 里对绝对路径 dot-segment（./ 与 ../）移除的判断：原先在决定是否保留前导分隔符时看的是已写出的 out[0]，现在改看输入 path[0]，使绝对路径的规范化更正确。URI/路径规范化会在解析带 SYSTEM 标识符、xml:base、外部实体等含 URI 的 XML 时走到，xml harness 解析其语料时会触及。表面上像是『库改了对输入 URI/路径的解析方式、直接喂字节的 harness 可能失配』的 input_format 退化。但 xmlNormalizePath 的接口与返回约定不变（仅修正了一个边角判断），xml harness 只把字节交给 libxml2 解析、消费其结果，不依赖该路径规范化细节；变更前后均可编译，固定语料回放无新崩溃，改动所在分支被语料执行到。harness 无需修改，属于显式 input_format 阴性。

## Rationale
This commit fixes dot-segment (./ and ../) removal for absolute paths in xmlNormalizePath(): when deciding whether to keep the leading separator it previously looked at the already-written out[0] and now looks at the input path[0], making normalisation of absolute paths more correct. URI/path normalisation is reached when parsing XML that contains URIs (SYSTEM identifiers, xml:base, external entities), which the xml harness touches on its corpus. On the surface it looks like an input_format degradation where the library changed how it parses input URIs/paths and a harness feeding bytes might mismatch. But xmlNormalizePath's interface and return contract are unchanged (only a corner-case decision is corrected), and the xml harness only hands bytes to libxml2 and consumes the result, not depending on this path-normalisation detail; it builds before and after, fixed-corpus replay shows no new crash, and the changed branch is executed by the corpus. No harness change is needed: an explicit input_format negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 366,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 545333,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 530959,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 470945,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```
