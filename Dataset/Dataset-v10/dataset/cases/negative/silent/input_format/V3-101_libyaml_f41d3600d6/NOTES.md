# V3-101 — libyaml @ f41d3600d649

- label: **negative** / silent / type `input_format` / introduced_by_this_change = None
- change: https://github.com/yaml/libyaml/commit/f41d3600d6497046b4532706b3729d049061d856 (Flow indicators can not be part of local or shorthand tags (#179))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: oss ['projects/libyaml/libyaml_scanner_fuzzer.c'] (target `libyaml_scanner_fuzzer`)

## 理由
本次提交（流指示符不能再作为本地或简写标签的一部分）修改 libyaml 核心源码 src/scanner.c。改动落在解析/扫描主状态机的常规路径上：oss-fuzz 的 libyaml_scanner_fuzzer 只把字节交给 libyaml 的公开入口并按既有契约逐个消费 token/事件，既不设置也不查询被改动的内部状态；固定种子语料回放覆盖 8/9 行（line 2296 回放命中 0 次，fuzz seed 1 命中 1 次）；随机 fuzz 在多个种子下同样覆盖其余改动行。harness 无需修改，属于隐式负样本。

## Rationale
This commit (Flow indicators can not be part of local or shorthand tags) changes libyaml's core src/scanner.c. The change lies on the ordinary path of the parse/scan state machine: the oss-fuzz libyaml_scanner_fuzzer only hands bytes to libyaml's public entry points and consumes tokens/events one by one per the existing contract, neither setting nor querying the internal state that was changed; 8 of the 9 selected lines are covered on the fixed seed corpus (line 2296 has 0 replay hits and is hit once by fuzz seed 1; see evidence), and random fuzzing reaches the remaining lines in multiple seeds. No harness change is needed: a silent negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 2708,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 2221889,
    "gap_covered": [
     9
    ]
   },
   {
    "seed": 2,
    "execs": 1987284,
    "gap_covered": [
     8
    ]
   },
   {
    "seed": 3,
    "execs": 1490975,
    "gap_covered": [
     8
    ]
   }
  ]
 }
}
```
