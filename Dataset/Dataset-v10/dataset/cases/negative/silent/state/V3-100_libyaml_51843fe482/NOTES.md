# V3-100 — libyaml @ 51843fe48257

- label: **negative** / silent / type `state` / introduced_by_this_change = None
- change: https://github.com/yaml/libyaml/commit/51843fe48257c6b7b6e70cdec1db634f64a40818 (Limit depth of nesting by default)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: oss ['projects/libyaml/libyaml_parser_fuzzer.c'] (target `libyaml_parser_fuzzer`)

## 理由
本次提交（默认启用嵌套深度限制，在解析节点时对缩进栈施加 MAX_NESTING_LEVEL 上限）修改 libyaml 核心源码 src/parser.c。改动落在解析/扫描主状态机的常规路径上：oss-fuzz 的 libyaml_parser_fuzzer 只把字节交给 libyaml 的公开入口并按既有契约逐个消费 token/事件，既不设置也不查询被改动的内部状态；固定种子语料回放中改动行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式负样本。

## Rationale
This commit (Limit depth of nesting by default) changes libyaml's core src/parser.c. The change lies on the ordinary path of the parse/scan state machine: the oss-fuzz libyaml_parser_fuzzer only hands bytes to libyaml's public entry points and consumes tokens/events one by one per the existing contract, neither setting nor querying the internal state that was changed; the changed lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 2691,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 5754243,
    "gap_covered": [
     14
    ]
   },
   {
    "seed": 2,
    "execs": 5377420,
    "gap_covered": [
     14
    ]
   },
   {
    "seed": 3,
    "execs": 5984180,
    "gap_covered": [
     14
    ]
   }
  ]
 }
}
```
