# V3-78 — cmark @ 33a3c4ddfa45

- label: **negative** / silent / type `state` / introduced_by_this_change = None
- change: https://github.com/commonmark/cmark/commit/33a3c4ddfa45701bbcb127f457e6cd989824903d (Blocks: handle zero-length chunks in cmark_parser_feed (#635))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/cmark-fuzz.c'] (target `cmark_fuzzer`)

## 理由
本次提交（Blocks: 处理 cmark_parser_feed 中的零长度块）修改 cmark 的 src/blocks.c。改动落在 markdown 解析/渲染的常规路径上：cmark_fuzzer 只把输入字节与固定配置交给公开入口，按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式阴性。

## Rationale
This commit (Blocks: handle zero-length chunks in cmark_parser_feed) changes cmark's src/blocks.c. The change lies on the ordinary markdown parse/render path: cmark_fuzzer only hands input bytes and a fixed configuration to the public entry points and consumes the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 704,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 4072851,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 4091767,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 4006597,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```
