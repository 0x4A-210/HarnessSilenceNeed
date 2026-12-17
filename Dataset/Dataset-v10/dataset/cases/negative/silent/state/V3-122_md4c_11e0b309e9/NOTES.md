# V3-122 — md4c @ 11e0b309e9b3

- label: **negative** / silent / type `state` / introduced_by_this_change = None
- change: https://github.com/mity/md4c/commit/11e0b309e9b349ebb705a47f08e2f82fcf2634a4 (md_analyze_line: Use memchr() to find the end of line...)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['test/fuzzers/fuzz-mdhtml.c'] (target `fuzz-mdhtml`)

## 理由
本次提交（md_analyze_line: 用 memchr 查找行尾）修改 md4c 的 src/md4c.c。改动落在 markdown 解析/渲染的常规路径上：fuzz-mdhtml 把输入前 8 字节解释为 parser_flags/renderer_flags（test/fuzzers/fuzz-mdhtml.c:20-25），其余字节交给公开入口 md_html()（line 29）并按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。本次改动为 MD_CTX 增加行尾扫描缓存状态并重写扫描路径，属于内部状态（state）变化；harness 无需修改，属于隐式 state 阴性。

## Rationale
This commit (md_analyze_line: Use memchr to find the end of line) changes md4c's src/md4c.c. The change lies on the ordinary markdown parse/render path: fuzz-mdhtml interprets the first 8 bytes as parser_flags/renderer_flags (test/fuzzers/fuzz-mdhtml.c:20-25) and hands the remaining bytes to the public entry md_html() (line 29), consuming the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. The change adds line-end scan cache state to MD_CTX and rewrites the scan path, an internal-state (state) change. No harness change is needed: a silent state negative.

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
    "execs": 5121853,
    "gap_covered": [
     13
    ]
   },
   {
    "seed": 2,
    "execs": 5356833,
    "gap_covered": [
     13
    ]
   },
   {
    "seed": 3,
    "execs": 5169605,
    "gap_covered": [
     13
    ]
   }
  ]
 }
}
```