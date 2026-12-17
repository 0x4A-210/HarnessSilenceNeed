# V3-132 — md4c @ 6240bca7f2c3

- label: **negative** / silent / type `input_format` / introduced_by_this_change = None
- change: https://github.com/mity/md4c/commit/6240bca7f2c39b9981086c021030295b6013c53b (md_analyze_permissive_autolink: Trim excess closing brackets and braces.)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['test/fuzzers/fuzz-mdhtml.c'] (target `fuzz-mdhtml`)

## 理由
本次提交（md_analyze_permissive_autolink: 去掉多余的右括号与花括号）修改 md4c 的 src/md4c.c。改动落在 markdown 解析/渲染的常规路径上：fuzz-mdhtml 把输入前 8 字节解释为 parser_flags/renderer_flags（test/fuzzers/fuzz-mdhtml.c:20-25），其余字节交给公开入口 md_html()（line 29）并按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。本次改动只调整 permissive autolink 对尾部右括号/花括号的解析规则，属于可接受输入语法（input_format）变化，未改任何 API 签名或内部状态；harness 无需修改，属于隐式 input_format 阴性。

## Rationale
This commit (md_analyze_permissive_autolink: Trim excess closing brackets and braces) changes md4c's src/md4c.c. The change lies on the ordinary markdown parse/render path: fuzz-mdhtml interprets the first 8 bytes as parser_flags/renderer_flags (test/fuzzers/fuzz-mdhtml.c:20-25) and hands the remaining bytes to the public entry md_html() (line 29), consuming the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. The change only adjusts how permissive autolinks trim trailing closing brackets/braces, an accepted-input-syntax (input_format) change with no API or state change. No harness change is needed: a silent input_format negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 8719,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 5315413,
    "gap_covered": [
     8
    ]
   },
   {
    "seed": 2,
    "execs": 5386402,
    "gap_covered": [
     8
    ]
   },
   {
    "seed": 3,
    "execs": 5279563,
    "gap_covered": [
     8
    ]
   }
  ]
 }
}
```