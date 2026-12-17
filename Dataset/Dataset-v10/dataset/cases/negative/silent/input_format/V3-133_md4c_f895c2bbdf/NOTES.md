# V3-133 — md4c @ f895c2bbdf8f

- label: **negative** / silent / type `input_format` / introduced_by_this_change = None
- change: https://github.com/mity/md4c/commit/f895c2bbdf8fe6fdcd5f5b5cc9edd2e29e6342b1 (Preserve punctuation in permissive autolink URL tails)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['test/fuzzers/fuzz-mdhtml.c'] (target `fuzz-mdhtml`)

## 理由
本次提交（保留 permissive autolink URL 尾部中的标点）修改 md4c 的 src/md4c.c。改动落在 markdown 解析/渲染的常规路径上：fuzz-mdhtml 把输入前 8 字节解释为 parser_flags/renderer_flags（test/fuzzers/fuzz-mdhtml.c:20-25），其余字节交给公开入口 md_html()（line 29）并按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。本次改动只调整 permissive autolink URL 尾部的标点保留规则，属于可接受输入语法（input_format）变化，未改任何 API 签名或内部状态；harness 无需修改，属于隐式 input_format 阴性。

## Rationale
This commit (Preserve punctuation in permissive autolink URL tails) changes md4c's src/md4c.c. The change lies on the ordinary markdown parse/render path: fuzz-mdhtml interprets the first 8 bytes as parser_flags/renderer_flags (test/fuzzers/fuzz-mdhtml.c:20-25) and hands the remaining bytes to the public entry md_html() (line 29), consuming the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. The change only adjusts punctuation preservation in permissive autolink URL tails, an accepted-input-syntax (input_format) change with no API or state change. No harness change is needed: a silent input_format negative.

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
    "execs": 5321410,
    "gap_covered": [
     10
    ]
   },
   {
    "seed": 2,
    "execs": 5337820,
    "gap_covered": [
     10
    ]
   },
   {
    "seed": 3,
    "execs": 5366560,
    "gap_covered": [
     10
    ]
   }
  ]
 }
}
```