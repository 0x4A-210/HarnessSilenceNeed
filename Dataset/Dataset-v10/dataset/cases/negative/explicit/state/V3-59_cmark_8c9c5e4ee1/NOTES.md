# V3-59 — cmark @ 8c9c5e4ee1e0

- label: **negative** / explicit / type `state` / introduced_by_this_change = None
- change: https://github.com/commonmark/cmark/commit/8c9c5e4ee1e065bbef9081ddb7c0f024e462c3f5 (keep list item open after a removed reference definition)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/cmark-fuzz.c'] (target `cmark_fuzzer`)

## 理由
本次提交修正列表项『是否曾有内容』的跨行状态跟踪：当一个充当引用定义的空节点在 finalize 时被移除，若其父节点是列表项，则给父节点打上 CMARK_NODE__ITEM_HAD_CONTENT 标志；随后 parse_node_item_prefix 在遇到空行续行时，除看 first_child 外也看该标志，以正确判断列表项是否该结束。这是 CommonMark 块解析跨行维护的内部状态，cmark_fuzzer 解析带列表的 markdown 时会走到。表面上像是『库改了解析器的内部状态契约、直接驱动它的 harness 可能失配』的 state 退化。但 md 渲染的公开行为并未改变对合法输入的既有结果，cmark_fuzzer 只把字节交给 cmark 解析并读取渲染输出，从不依赖该内部标志；变更前后均可编译，固定语料回放无新崩溃，新增的状态标志设置与读取行被语料执行到。harness 无需修改，属于显式 state 阴性。

## Rationale
This commit fixes the cross-line state tracking of whether a list item has ever had content: when a blank node that served as a reference definition is removed during finalize and its parent is a list item, the parent is marked with CMARK_NODE__ITEM_HAD_CONTENT; parse_node_item_prefix then, on a blank continuation line, consults that flag in addition to first_child to decide correctly whether the list item should end. This is internal state the CommonMark block parser maintains across lines, which cmark_fuzzer reaches when parsing markdown with lists. On the surface it looks like a state degradation where the library changed the parser's internal state contract and a harness driving it might mismatch. But the public rendering behaviour is unchanged for existing valid input, and cmark_fuzzer only hands bytes to cmark and reads the rendered output, never depending on this internal flag; it builds before and after, fixed-corpus replay shows no new crash, and the new state-flag set and read lines are executed by the corpus. No harness change is needed: an explicit state negative.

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
