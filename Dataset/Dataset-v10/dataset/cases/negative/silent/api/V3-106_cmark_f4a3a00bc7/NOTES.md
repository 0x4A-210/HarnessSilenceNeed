# V3-106 — cmark @ f4a3a00bc7d2

- label: **negative** / silent / type `api` / introduced_by_this_change = None
- change: https://github.com/commonmark/cmark/commit/f4a3a00bc7d28b9e45f13e0674e2fbd95161d9e1 (Refactor: Use O(1) dereferencing for emptiness checks instead of strlen)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/cmark-fuzz.c'] (target `cmark_fuzzer`)

## 理由
本次提交（重构：用 O(1) 解引用判断空串）修改 cmark 的 src/commonmark.c 中公开渲染入口 cmark_render_commonmark 的 S_render_node 路径（把 strlen(title) > 0 换成 title[0]，等价无行为变化）。与同类渲染输出改动（V3-113/V3-115/V3-117/V3-119）一致，归为 api 类型；cmark_fuzzer 只把输入字节交给公开入口并按既有契约消费输出；固定语料回放中改动行被覆盖（432 命中 114、449 命中 23），fuzz 多个种子同样覆盖（如种子 1: 4345/320）。harness 无需修改，属于隐式 api 阴性。

## Rationale
This commit ('Refactor: Use O(1) dereferencing for emptiness checks instead of strlen') edits the S_render_node path of the public renderer cmark_render_commonmark in src/commonmark.c (strlen(title) > 0 -> title[0], lines 432/449; an equivalent, behaviour-preserving refactor). Consistent with the other renderer-output cases (V3-113/115/117/119) it is classified as api; cmark_fuzzer only hands input bytes to the public entry points and consumes the output per the existing contract; the changed lines are covered by the fixed corpus (432: 114 hits, 449: 23 hits) and by fuzzing in multiple seeds (seed 1: 4345 / 320). No harness change is needed: a silent api negative.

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
    "execs": 4138098,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 2,
    "execs": 4265182,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 3,
    "execs": 4214658,
    "gap_covered": [
     2
    ]
   }
  ]
 }
}
```
