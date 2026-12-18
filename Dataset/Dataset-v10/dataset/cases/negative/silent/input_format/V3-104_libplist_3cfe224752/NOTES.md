# V3-104 — libplist @ 3cfe22475244

- label: **negative** / silent / type `input_format` / introduced_by_this_change = None
- change: https://github.com/libimobiledevice/libplist/commit/3cfe22475244cc1e924b6fd189234c130d6c5914 (xplist: accept a self-closing <key/> as an empty key)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xplist_fuzzer.cc'] (target `xplist_fuzzer`)

## 理由
本次提交（xplist: 接受自闭合的 <key/> 作为空键）此前自闭合的 <key/> 会被当作普通标量处理，无法在 PLIST_DICT 中形成空键；改动在标量分支前特判：标签为 key、尚无 keyname、父节点为字典时，以空字符串作为键并丢弃这个标量子节点。这是字典解析状态（尚未设置 key）与 XML 输入形态之间的边界处理。xplist_fuzzer 只把字节交给 plist_from_xml() 并按既有契约消费结果树，不触碰解析器内部状态；固定种子语料回放中上述行被求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式 input_format 阴性。

## Rationale
This commit (xplist: accept a self-closing <key/> as an empty key) fixes a defect in libplist's XML plist parser. The changed lines are on the ordinary node_from_xml() path: xplist_fuzzer only hands bytes to plist_from_xml() and consumes the resulting tree per the existing contract, without touching parser-internal state; the selected lines are evaluated on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent input_format negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 18,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 2819394,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 3700997,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 3164943,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```
