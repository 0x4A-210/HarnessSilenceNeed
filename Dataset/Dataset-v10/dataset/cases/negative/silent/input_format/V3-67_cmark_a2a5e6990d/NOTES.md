# V3-67 — cmark @ a2a5e6990d28

- label: **negative** / silent / type `input_format` / introduced_by_this_change = None
- change: https://github.com/commonmark/cmark/commit/a2a5e6990d283c1ec227c6f5742c7845bb9512b5 (decode entities and backslash escapes in one pass)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/cmark-fuzz.c'] (target `cmark_fuzzer`)

## 理由
本次提交把实体引用与反斜杠转义的解码合并为单遍函数 cmark_unescape_string（src/inlines.c）：在一次遍历里扫描普通字符段并整体拷贝，遇到反斜杠按标点转义处理，遇到 & 调用 houdini_unescape_ent 解码实体，从而保证被转义的 & 不会再启动实体、已解码的实体也不会再被当作反斜杠转义。该函数由 cmark_clean_url / cmark_clean_title 在解析链接的 URL 与标题时调用。cmark_fuzzer 以 cmark_parse_document 解析任意 markdown，语料中带 ](...) 的链接会走到这段新代码：变更前后均可编译，固定语料回放无新崩溃，新实现的主循环（拷贝普通段、解码实体）被 fuzz 执行到。解码结果与文档语义不变，harness 只解析再释放，无需感知这段重构，属于非本次可见需求的隐式 input_format 阴性。

## Rationale
This commit merges entity-reference and backslash-escape decoding into a single-pass function cmark_unescape_string (src/inlines.c): in one scan it copies runs of ordinary characters, handles backslash escapes of punctuation, and on '&' calls houdini_unescape_ent to decode an entity, so an escaped '&' no longer starts an entity and a decoded entity is never re-read as a backslash escape. The function is called by cmark_clean_url / cmark_clean_title while parsing link URLs and titles. cmark_fuzzer parses arbitrary markdown via cmark_parse_document, and corpus inputs containing ](...) links reach this new code: it builds before and after, fixed-corpus replay shows no new crash, and the new main loop (copy ordinary runs, decode entities) is executed under fuzzing. The decoded result and document semantics are unchanged, and the harness only parses and frees without needing to know about the refactor: a silent input_format negative, not a visible need introduced by this change.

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
    "execs": 4178902,
    "gap_covered": [
     5
    ]
   },
   {
    "seed": 2,
    "execs": 4418086,
    "gap_covered": [
     5
    ]
   },
   {
    "seed": 3,
    "execs": 4399544,
    "gap_covered": [
     5
    ]
   }
  ]
 }
}
```
