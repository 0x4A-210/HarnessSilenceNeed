# V3-99 — libyaml @ 2ca0fab2b910

- label: **negative** / silent / type `state` / introduced_by_this_change = None
- change: https://github.com/yaml/libyaml/commit/2ca0fab2b9102fc90baeb244e011579b7d38b1b4 (Check combined nesting depth limit)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: oss ['projects/libyaml/libyaml_scanner_fuzzer.c'] (target `libyaml_scanner_fuzzer`)

## 理由
本次提交（Check combined nesting depth limit）修正嵌套深度上限的计量口径：此前 yaml_parser_increase_flow_level() 只拿 flow_level 与 MAX_NESTING_LEVEL 比较，而 yaml_parser_roll_indent() 只对 block 缩进栈单独比较，两条计数互相独立，因此可以同时叠出 flow_level 个流式层级与 MAX_NESTING_LEVEL 个块层级，总深度接近两倍上限。改动把两者合并：increase_flow_level() 改为比较 flow_level + (indents.top - indents.start) >= MAX_NESTING_LEVEL（第 1184 行），roll_indent() 改为以 MAX_NESTING_LEVEL - flow_level 作为块栈的剩余配额（第 1238 行）。这属于解析器内部栈深度状态的一致性约束，而非对外接口或错误码的变化。oss-fuzz 的 libyaml_scanner_fuzzer 只把字节交给 yaml_parser_scan() 并逐个消费 token，不设置也不查询嵌套深度上限；固定种子语料（2708 个）里本来就含有足够深的流式与块嵌套，两条新增判断在回放中分别被求值 31892 / 10704 次，因此随机 fuzz 在多个种子下同样必然覆盖，harness 无需任何修改。属于隐式 state 阴性。

## Rationale
This commit (Check combined nesting depth limit) fixes how the nesting-depth budget is accounted: previously yaml_parser_increase_flow_level() compared only flow_level against MAX_NESTING_LEVEL, while yaml_parser_roll_indent() checked the block indent stack separately, so the two counters were independent and a document could stack MAX_NESTING_LEVEL flow levels on top of MAX_NESTING_LEVEL block levels, roughly doubling the effective limit. The change combines them: increase_flow_level() now compares flow_level + (indents.top - indents.start) >= MAX_NESTING_LEVEL (line 1184) and roll_indent() uses MAX_NESTING_LEVEL - flow_level as the remaining quota for the block stack (line 1238). This is a consistency constraint on the parser's internal stack-depth state, not an outward API or error-code change. The oss-fuzz libyaml_scanner_fuzzer only hands bytes to yaml_parser_scan() and consumes tokens; it neither sets nor queries the depth limit, and the fixed seed corpus (2708 inputs) already contains sufficiently deep flow and block nesting, so both new conditions are evaluated 31892 / 10704 times on replay and random fuzzing necessarily reaches them in multiple seeds. No harness change is needed: a silent state negative.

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
    "execs": 5215964,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 2,
    "execs": 5322759,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 3,
    "execs": 4832205,
    "gap_covered": [
     2
    ]
   }
  ]
 }
}
```
