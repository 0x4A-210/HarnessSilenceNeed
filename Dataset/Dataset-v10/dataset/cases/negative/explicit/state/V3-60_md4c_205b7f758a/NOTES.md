# V3-60 — md4c @ 205b7f758a09

- label: **negative** / explicit / type `state` / introduced_by_this_change = None
- change: https://github.com/mity/md4c/commit/205b7f758a096dd5492bb37a15af6d4229be626f (Fix list item closure after two blank lines)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['test/fuzzers/fuzz-mdhtml.c'] (target `fuzz-mdhtml`)

## 理由
本次提交修正『两个空行后列表项是否应闭合』的判定：给 MD_CONTAINER 新增 li_block_byte_end 与 li_has_content 两个跨行维护的状态字段，在 md_enter_child_containers 里记录列表项 opener 之后的字节位置，并在 md_analyze_line 里据这两个状态（而非旧的按 block 字节大小启发式）判断是否弹出列表项。这是 CommonMark 列表块解析跨行维护的内部状态，fuzz-mdhtml 解析带列表与空行的 markdown 时会走到。表面上像是『库改了解析器内部状态契约、直接驱动它的 harness 可能失配』的 state 退化。但 md_html 的公开渲染对合法输入结果不变，fuzz-mdhtml 只把字节交给 md_html 渲染、读取输出，从不依赖这些内部状态字段；变更前后均可编译，固定语料回放无新崩溃，新增的状态记录与判定行被语料执行到。harness 无需修改，属于显式 state 阴性。

## Rationale
This commit fixes whether a list item should close after two blank lines: it adds two cross-line state fields li_block_byte_end and li_has_content to MD_CONTAINER, records the byte position after the list-item opener in md_enter_child_containers, and in md_analyze_line decides whether to pop the list item from those states (instead of the old heuristic on block byte size). This is internal state the CommonMark list-block parser maintains across lines, which fuzz-mdhtml reaches when parsing markdown with lists and blank lines. On the surface it looks like a state degradation where the library changed the parser's internal state contract and a harness driving it might mismatch. But md_html's public rendering is unchanged for valid input, and fuzz-mdhtml only hands bytes to md_html and reads the output, never depending on these internal state fields; it builds before and after, fixed-corpus replay shows no new crash, and the new state-record and decision lines are executed by the corpus. No harness change is needed: an explicit state negative.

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
 "patch_cov": 1.0
}
```
