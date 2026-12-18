# V3-121 — md4c @ 89a9bf422f9f

- label: **negative** / silent / type `input_format` / introduced_by_this_change = None
- change: https://github.com/mity/md4c/commit/89a9bf422f9fe1bd45aaa0af6e14b2be60d57ac1 (Only pair "||" runs as spoiler marks)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['test/fuzzers/fuzz-mdhtml.c'] (target `fuzz-mdhtml`)

## 理由
本次提交（仅把成对的 || 视作 spoiler 标记）修改 md4c 的 src/md4c.c。改动落在 markdown 解析/渲染的常规路径上：fuzz-mdhtml 把输入前 8 字节解释为 parser_flags/renderer_flags（test/fuzzers/fuzz-mdhtml.c:20-25），其余字节交给公开入口 md_html()（line 29）并按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。本次改动把 || 的 spoiler 标记配对规则限定为成对出现，属于可接受输入语法（input_format）的变化；harness 无需修改，属于隐式 input_format 阴性。

## Rationale
This commit (Only pair || runs as spoiler marks) changes md4c's src/md4c.c. The change lies on the ordinary markdown parse/render path: fuzz-mdhtml interprets the first 8 bytes as parser_flags/renderer_flags (test/fuzzers/fuzz-mdhtml.c:20-25) and hands the remaining bytes to the public entry md_html() (line 29), consuming the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. The change restricts spoiler mark pairing to paired || runs, an accepted-input-syntax (input_format) change. No harness change is needed: a silent input_format negative.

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
    "execs": 5204230,
    "gap_covered": [
     3
    ]
   },
   {
    "seed": 2,
    "execs": 5178906,
    "gap_covered": [
     3
    ]
   },
   {
    "seed": 3,
    "execs": 5296758,
    "gap_covered": [
     3
    ]
   }
  ]
 }
}
```