# V3-127 — libxml2 @ 944cc23c84b9

- label: **positive** / explicit / type `state` / introduced_by_this_change = True
- change: https://github.com/GNOME/libxml2/commit/944cc23c84b979353b2d2c6e9921299ffd8f9b70 (tree: Fix handling of empty strings in xmlNodeParseContent)
- origin: real_commit; route: historical_harness_fix; gt: historical_fix
- harness: intree ['fuzz/api.c'] (target `api`)
- fix H: https://github.com/GNOME/libxml2/commit/de3221b17931386dc268f43d926d22db110640a2

## 理由
本次提交 M（944cc23c，2024-07-03，tree: Fix handling of empty strings in xmlNodeParseContent）是真实的库改动：xmlNodeParseContentInternal 的早退条件从 `if (value == NULL)` 改为 `if ((value == NULL) || (value[0] == 0))`，空值（非 NULL 但首字节为 0）不再走原来的“生成一个内容为空的文本节点”路径，而是直接 goto done，使 xmlStringGetNodeList / xmlStringLenGetNodeList 对空串返回 NULL；M 同时只在 testparser.c 增加回归测试，没有触碰任何 harness 文件。libxml2 自带的 fuzz 目标 fuzz/api.c 是一个用 fuzz 字节驱动 xmlTree API 的寄存器虚拟机：对 OP_XML_STRING_GET_NODE_LIST / OP_XML_STRING_LEN_GET_NODE_LIST 它记录 `oomReport = (value != NULL && list == NULL)`，把“值非空但返回空链表”当成注入分配失败；每个 opcode 结束后 xmlFuzzCheckMallocFailure(opName, oomReport) 会把 oomReport 与分配器注入标志 fuzzAllocFailed 比较，不一致就 abort 并打印 '<func>: malloc failure erroneously reported'。M 让空串的合法返回变成 NULL，于是旧 harness 的 OOM 记账状态被打破，凡走到这两个 opcode 且寄存器里是非 NULL 空串的输入都会 abort——这是库的语义变化导致 harness 状态机崩溃，不是库自身的 bug（库对空值返回 NULL 是新契约）。M^1（46ec621e）上同一组输入正常返回空文本节点，回放无崩溃；H（de3221b1，2024-07-06，fuzz: Adjust for xmlNodeParseContent changes）把两处判断改为 `value != NULL && value[0] != 0 && list == NULL`（同一提交里 tree.c 的两个 hunk 只是文档注释），修复后的 harness 在 lib(M) 上不再崩溃。手工构造的 8 字节输入 00 00 01 90 01 5c 0a 74（OP_CREATE_STRING + 空串编码 + OP_XML_STRING_GET_NODE_LIST）在 lib(M^1) 上 rc=0，在 lib(M) 上以 libFuzzer deadly signal（rc=77）退出并打印 'xmlStringGetNodeList: malloc failure erroneously reported'。本样例固定使用的 M^1 项目 seed 语料共 42 条，其中 24 条在 lib(M) 上单独回放时都以同一条消息 abort（例如 088b4fc7、089a96d4、09936c2b），在 lib(M^1) 上全部 rc=0；此外独立在 M^1 上跑 300 秒 libFuzzer（seed 7）也能自行产生同类触发输入（例如 0f 25 f0 fd 65 75：op 101 xmlNodeBufGetContent 在空节点上留下空串寄存器，随后 op 117 xmlStringLenGetNodeList 触发同一条 abort）。

## Rationale
Commit M (944cc23c, 2024-07-03, 'tree: Fix handling of empty strings in xmlNodeParseContent') is a real library change: xmlNodeParseContentInternal's early return changes from `if (value == NULL)` to `if ((value == NULL) || (value[0] == 0))`, so an empty (non-NULL) value no longer produces a text node with empty content but jumps to done, making xmlStringGetNodeList / xmlStringLenGetNodeList return NULL for empty strings. M only adds a regression test in testparser.c and touches no harness file. libxml2's in-tree fuzz target fuzz/api.c is a register VM that runs xmlTree API calls from fuzz bytes: for OP_XML_STRING_GET_NODE_LIST / OP_XML_STRING_LEN_GET_NODE_LIST it sets `oomReport = (value != NULL && list == NULL)`, i.e. it assumes a NULL node list with a non-NULL value means an injected allocation failure; after every opcode xmlFuzzCheckMallocFailure(opName, oomReport) aborts with '<func>: malloc failure erroneously reported' when oomReport disagrees with fuzzAllocFailed, the flag maintained by the allocator-injection wrapper in fuzz.c. M turns the legitimate empty-string result into NULL, so the old harness's OOM bookkeeping state is corrupted and every input that reaches those opcodes with a non-NULL empty string aborts. This is the library's semantic change breaking the harness state machine, not a library bug (returning NULL for an empty value is the new contract). At M^1 (46ec621e) the same inputs return an empty text node and replay cleanly; H (de3221b1, 2024-07-06, 'fuzz: Adjust for xmlNodeParseContent changes') changes both checks to `value != NULL && value[0] != 0 && list == NULL` (the two tree.c hunks in the same commit are doc comments only), and the fixed harness no longer crashes on lib(M). A hand-built 8-byte input 00 00 01 90 01 5c 0a 74 (OP_CREATE_STRING + empty-string encoding + OP_XML_STRING_GET_NODE_LIST) exits rc=0 on lib(M^1) and dies with libFuzzer's deadly signal (rc=77) on lib(M), printing 'xmlStringGetNodeList: malloc failure erroneously reported'. The 42-file M^1 project seed corpus used by this sample contains 24 seeds that individually abort at lib(M) with that message (e.g. 088b4fc7, 089a96d4, 09936c2b) and all exit rc=0 at lib(M^1); independently, a 300 s libFuzzer run at M^1 (seed 7) also produces reproducers of the same class (e.g. 0f 25 f0 fd 65 75: op 101 xmlNodeBufGetContent leaves an empty string register from an empty xmlBufferDetach on a NULL node, then op 117 xmlStringLenGetNodeList triggers the same abort).

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok",
  "h(fix) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 42,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 1,
  "crashes_fixed_harness_lib_M": 0
 },
 "explicit_signal": "runtime_failure_on_replay"
}
```
