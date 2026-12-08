# V3-50 — md4c @ be8a0fec7ec0

- label: **negative** / explicit / type `input_format` / introduced_by_this_change = None
- change: https://github.com/mity/md4c/commit/be8a0fec7ec0aacb1bfb365da2813e5b693d24f0 (md_analyze_line: Generalize the shortcut...)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['test/fuzzers/fuzz-mdhtml.c'] (target `fuzz-mdhtml`)

## 理由
本次提交改写 md_analyze_line() 里判定一行所属『隐式父容器』（列表嵌套层级）的快捷逻辑：原来只在『与上一行 beg 完全相同』时整段套用缓存区间 [last_n_implicit_parents_beg, last_n_implicit_parents_end]，现在改为在逐个推进 n_parents 跳过非引用容器的循环内，只要当前 n_parents 落在缓存区间内就直接跳到区间末尾。这是 CommonMark 块结构（列表/引用嵌套）解析的核心行为，改动落在 harness 每次解析都会经过的 md_analyze_line 上，表面上像是『库改了输入块结构的解析方式、直接喂 markdown 的 harness 可能失配』的 input_format 退化。但 md_markdown 的公开行为（同一输入产生同一 HTML）并未改变，这只是等价的提速；fuzz-mdhtml 只把字节交给 md_html() 渲染、从不依赖容器层级的中间计算方式；变更前后均可编译，固定语料回放无新崩溃，改写后的容器推进循环被语料执行到。harness 无需修改，属于显式 input_format 阴性。

## Rationale
This commit rewrites the shortcut in md_analyze_line() that decides a line's implicit parent containers (list/quote nesting depth). Previously it reused the cached range [last_n_implicit_parents_beg, last_n_implicit_parents_end] only when the line began exactly where the previous one did; now, inside the loop that advances n_parents past non-blockquote containers, it jumps straight to the end of the cached range whenever the current n_parents falls inside it. This is core CommonMark block-structure (list/quote nesting) parsing, on md_analyze_line, which the harness exercises on every parse, so on the surface it looks like an input_format degradation where the library changed how the input's block structure is parsed and a harness feeding markdown might mismatch. But the public behaviour of md_html() (same input, same HTML) is unchanged — this is an equivalent speed-up — and fuzz-mdhtml only hands bytes to md_html() for rendering and never depends on how the container depth is computed; it builds before and after, fixed-corpus replay shows no new crash, and the rewritten container-advance loop is executed by the corpus. No harness change is needed: an explicit input_format negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 8363,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
