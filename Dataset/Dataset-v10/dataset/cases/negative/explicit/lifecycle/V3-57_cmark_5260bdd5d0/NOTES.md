# V3-57 — cmark @ 5260bdd5d0a1

- label: **negative** / explicit / type `lifecycle` / introduced_by_this_change = None
- change: https://github.com/commonmark/cmark/commit/5260bdd5d0a1654a4166678c76b8d1300d07108c (fix size overflow in S_strbuf_grow_by and S_parser_feed)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/cmark-fuzz.c'] (target `cmark_fuzzer`)

## 理由
本次提交修复 cmark 内部字符串缓冲增长时的整数溢出：S_strbuf_grow_by() 原先直接用 buf->size + add 作为目标容量，当二者之和回绕为负时会跳过增长；现在改为当 add 超过 INT32_MAX - buf->size 时取 INT32_MAX（随后由 cmark_strbuf_grow 触及上限报错），否则照常。该函数在解析/渲染过程中每次向输出或行缓冲追加数据都会被调用，cmark_fuzzer 解析任意 markdown 时必经。缓冲容量的计算与增长属于内部内存管理，表面上像是『库改了被调用缓冲 API 的分配生命周期、直接驱动它的 harness 可能失配』的 lifecycle 退化。但返回与追加语义不变（合法输入下结果一致），cmark_fuzzer 只把字节交给 cmark 解析并读取渲染结果，从不依赖缓冲的增长算法；变更前后均可编译，固定语料回放无新崩溃，改写后的 grow_by 计算被语料执行到。harness 无需修改，属于显式 lifecycle 阴性。

## Rationale
This commit fixes an integer overflow when cmark grows an internal string buffer: S_strbuf_grow_by() previously used buf->size + add directly as the target capacity, which, when the sum wrapped to a negative value, skipped the growth; it now clamps to INT32_MAX when add exceeds INT32_MAX - buf->size (cmark_strbuf_grow then hits its limit and errors), and otherwise behaves as before. This function is called on every append to the output or line buffer during parsing/rendering, which cmark_fuzzer always exercises when parsing arbitrary markdown. Computing and growing the buffer capacity is internal memory management, so on the surface it looks like a lifecycle degradation where the library changed the allocation lifecycle of a called buffer API and a harness driving it might mismatch. But the append and return semantics are unchanged (identical results on valid input), and cmark_fuzzer only hands bytes to cmark and reads the rendered output, never depending on the buffer growth algorithm; it builds before and after, fixed-corpus replay shows no new crash, and the rewritten grow_by computation is executed by the corpus. No harness change is needed: an explicit lifecycle negative.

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
 "patch_cov": 1.0
}
```
