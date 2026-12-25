# V3-53 — libxml2 @ 2034036d2e8d

- label: **negative** / silent / type `input_format` / introduced_by_this_change = None
- change: https://github.com/GNOME/libxml2/commit/2034036d2e8d5f1eac8302aa477ff563aa4670c6 (xmlstring: Reject lead bytes from 0xF8 in xmlGetUTF8Char)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xml.c'] (target `xml`)

## 理由
本次提交在 xmlGetUTF8Char() 解码 4 字节 UTF-8 序列的分支里补了一条检查：当首字节 c >= 0xF8 时直接跳到错误处理。固定语料与本地普通输入均未命中第 860、861 行。已有三个 fuzz 种子均命中第 860 行的条件判断，但没有命中第 861 行的错误返回。 verification/experiments.json 记录的 366 份固定输入无新增崩溃，两条目标行均为零命中。fuzz_M.without_fix 中种子 1、2、3 对第 860 行分别命中 4716、19958、22629 次，第 861 行均为零。按仓库复核要求，固定语料覆盖这一项未通过；现有证据也不足以改判阳性。

## Rationale
This commit adds a check to the 4-byte branch of xmlGetUTF8Char(): when the lead byte c >= 0xF8 it goes straight to error handling. The fixed corpus and local normal-input run did not hit lines 860 or 861. All three recorded fuzz seeds evaluated the condition at line 860 without taking the error path at line 861. verification/experiments.json records 366 fixed inputs, zero new crashes, and zero hits on both target lines. In fuzz_M.without_fix, seeds 1/2/3 recorded 4716/19958/22629 hits on line 860 and zero on line 861. The fixed-corpus coverage requirement for the negative label remains unmet; the current evidence does not establish a positive label.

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
 "patch_cov": 0.5,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 537836,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 455870,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 619404,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```
