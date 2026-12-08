# V3-68 — lz4 @ 4c29e7f4b3b3

- label: **negative** / explicit / type `api` / introduced_by_this_change = None
- change: https://github.com/lz4/lz4/commit/4c29e7f4b3b328c19b0a5387c03f9d48ed4082a9 (Merge pull request #2112 from arter97/dev)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['ossfuzz/compress_frame_fuzzer.c'] (target `compress_frame_fuzzer`)

## 理由
本次提交在 LZ4 核心压缩函数 LZ4_compress_generic_validated() 里把局部变量 current 重命名为 curIndex（并同步更新 assert、LZ4_putIndexOnHash 调用与 DEBUGLOG 文本），是一次纯命名/可读性整理，压缩行为与字节输出完全不变。该函数是 compress_frame_fuzzer 每次压缩都要走的核心匹配循环，故改动行必经。表面上像是『库改了被调用压缩 API 的内部实现、直接驱动它的 harness 可能失配』的 api 退化。但这只是变量改名、语义零变化，harness 只把输入派生为 preferences 后压缩、检查返回值与往返正确性，从不依赖内部变量名；变更前后均可编译，固定语料回放无新崩溃，改名后的索引计算与 putIndexOnHash 行被语料执行到。harness 无需修改，属于显式 api 阴性。

## Rationale
This commit renames the local variable current to curIndex inside LZ4's core compression function LZ4_compress_generic_validated() (updating the assert, the LZ4_putIndexOnHash call and a DEBUGLOG string to match) — a pure naming/readability cleanup with no change to compression behaviour or byte output. That function is the core match loop every compression goes through, which compress_frame_fuzzer always reaches, so the changed lines are executed. On the surface it looks like an api degradation where the library changed the internals of a called compression API and a harness driving it might mismatch. But this is only a variable rename with zero semantic change; the harness derives preferences from the input, compresses and checks the return value and round-trip, never depending on internal variable names; it builds before and after, fixed-corpus replay shows no new crash, and the renamed index computation and putIndexOnHash lines are executed by the corpus. No harness change is needed: an explicit api negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 2071,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
