# V3-79 — xz @ eb518446e578

- label: **negative** / explicit / type `state` / introduced_by_this_change = None
- change: https://github.com/tukaani-project/xz/commit/eb518446e578acf079abae5f1ce28db7b6e59bc1 (liblzma: LZMA decoder: Get rid of next_state[].)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['tests/ossfuzz/fuzz_decode_alone.c'] (target `fuzz_decode_alone`)

## 理由
本次提交重构 LZMA 解码器内部的 literal 状态转移：删除 lzma_decode() 中的 next_state[] 查表，改为在字面量解码前调用 update_literal_normal()/update_literal_matched() 宏直接更新 state，并让编码器复用同一组宏。该 state 是 LZMA 解码状态机跨符号维护的核心内部状态（literal/match/rep 状态），决定后续符号的上下文选择，属于状态维护与状态转移语义的改动。fuzz_decode_alone 逐字节驱动 .lzma（LZMA1 alone）解码，固定种子语料中的合法与损坏 .lzma 输入都会执行到这些热路径。表面上像是『库改了内部状态机编码、依赖解码器内部状态的调用方可能失配』的 state 退化；但这里新旧实现只是用等价分支替代查表，对外输出与错误码不变，harness 只喂字节并读取结果，不依赖该内部表示；变更前后 h(M^1) 均可编译，固定语料 ASan 回放无新崩溃，且所选状态更新行在固定语料回放中被实际覆盖（显式）。harness 无需修改，属于显式 state 阴性。

## Rationale
This commit refactors the LZMA decoder's internal literal state transition: it removes the next_state[] lookup table from lzma_decode() and instead calls the update_literal_normal()/update_literal_matched() macros before decoding a literal to update state directly, with the encoder reusing the same macros. This state is the decoder state machine's core cross-symbol internal state (literal/match/rep state) that selects context for following symbols, so the change alters state maintenance and transition representation. fuzz_decode_alone feeds .lzma (LZMA1 alone) bytes to the decoder, and the valid and damaged .lzma inputs in the fixed seed corpus reach these hot paths. On the surface it looks like a state degradation where the library changes its internal state-machine encoding and a caller depending on decoder state might mismatch. However, the old and new implementations are equivalent branch-based updates replacing a table, with unchanged output and error codes; the harness only supplies bytes and reads results, never relying on this internal representation. The unmodified harness compiles against both library versions, fixed-corpus ASan replay introduces no new crash, and the selected state-update lines are covered during fixed-corpus replay (explicit). No harness change is needed: an explicit state negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 8,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 0.5
}
```
