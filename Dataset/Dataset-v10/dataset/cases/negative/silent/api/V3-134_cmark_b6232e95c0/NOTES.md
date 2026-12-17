# V3-134 — cmark @ b6232e95c028

- label: **negative** / silent / type `api` / introduced_by_this_change = None
- change: https://github.com/commonmark/cmark/commit/b6232e95c028eee78cdbc84a608815d6a945909c (Refactor: Use snprintf return value instead of redundant strlen)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/cmark-fuzz.c'] (target `cmark_fuzzer`)

## 理由
本次提交（用 snprintf 返回值替代多余的 strlen）修改 cmark 的 src/commonmark.c 中 S_render_node 的列表渲染路径（marker_width 直接取 snprintf 返回值，等价内部重构，第 229 行）。与同类渲染输出改动一致归为 api 类型；cmark_fuzzer 只把输入字节交给公开入口按既有契约消费输出；固定语料回放中改动行被覆盖（229: 68 次），fuzz 多个种子同样覆盖（种子 1: 1162 次）。harness 无需修改，属于隐式 api 阴性。

## Rationale
This commit ('Refactor: Use snprintf return value instead of redundant strlen') edits the list-rendering branch of S_render_node in src/commonmark.c line 229 (marker_width is taken directly from the snprintf return value; an equivalent internal refactor of the public renderer path cmark_render_commonmark). Consistent with the other renderer-output cases it is classified as api; cmark_fuzzer only hands input bytes to the public entry points and consumes the output per the existing contract; the changed line is covered by the fixed corpus (229: 68 hits) and by fuzzing in multiple seeds (seed 1: 1162). No harness change is needed: a silent api negative.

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
    "execs": 4182562,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 4264653,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 4227578,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```
