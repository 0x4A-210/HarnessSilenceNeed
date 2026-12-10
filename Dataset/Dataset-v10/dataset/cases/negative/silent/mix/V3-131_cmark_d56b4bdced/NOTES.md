# V3-131 — cmark @ d56b4bdced75

- label: **negative** / silent / type `mix` api (strbuf length int->ptrdiff_t) + state/buffer (buffer growth, UTF-8) / introduced_by_this_change = None
- change: https://github.com/commonmark/cmark/commit/d56b4bdced7563c7bd596f8f80dd0521eb8ca34a (take ptrdiff_t lengths in strbuf functions)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['src/cmark.c'] (target `cmark_fuzzer`)

## 理由
本次提交把 strbuf 长度参数由 int 改为 ptrdiff_t,同步调整 buffer.c/buffer.h/utf8.c/blocks.c 各处长度传递与比较。cmark_fuzzer 把任意字节喂给 cmark_parse_document,解析中 strbuf 追加/比较(缓冲生长与 UTF-8 处理)是每次输入必经路径。改动落在主路径长度类型与比较表达式,变更前后均可编译、固定语料回放无新崩溃、语料覆盖这些行(实测命中);类型放宽不改变结果语义。属同时涉及签名/类型(api)与缓冲/UTF-8 处理(state)两维的隐式 mix 阴性,harness 无需修改。

## Rationale
Changes strbuf length params int->ptrdiff_t across buffer.c/buffer.h/utf8.c/blocks.c. cmark_fuzzer feeds arbitrary bytes to cmark_parse_document; strbuf append/compare is on every input path. Builds before/after, replay has no new crash, corpus covers these lines, widening the type keeps semantics. Silent mix negative spanning api + state/buffer.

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
    "execs": 3911439,
    "gap_covered": [
     9
    ]
   },
   {
    "seed": 2,
    "execs": 3782899,
    "gap_covered": [
     9
    ]
   },
   {
    "seed": 3,
    "execs": 4051412,
    "gap_covered": [
     9
    ]
   }
  ]
 }
}
```
