# V3-72 — utf8proc @ 701fbc4ed8ac

- label: **negative** / explicit / type `api` / introduced_by_this_change = None
- change: https://github.com/JuliaStrings/utf8proc/commit/701fbc4ed8ac8b2a24634ef6587f9ff941b74831 (silence warnings: use int32_t for chars more consistently (#282))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['test/fuzzer.c'] (target `utf8proc_fuzzer`)

## 理由
本次提交在 utf8proc_normalize_utf32() 的组合（composition）循环里把 current_char / current_property 的声明从函数作用域下移到循环体内，并统一使用 int32_t，属于作用域收紧与类型一致性的内部整理，规范化算法与输出完全不变。该循环在任何需要组合的规范化（NFC/NFKC）中逐码点执行，utf8proc_fuzzer 对输入按不同选项调用 utf8proc_map 时会走到。表面上像是『库改了被调用规范化 API 的内部实现、直接驱动它的 harness 可能失配』的 api 退化。但公开行为（同输入同输出）不变，utf8proc_fuzzer 只调用规范化接口并消费结果，不依赖内部变量作用域；变更前后均可编译，固定语料回放无新崩溃，循环体内的取码点与取属性行被语料执行到。harness 无需修改，属于显式 api 阴性。

## Rationale
This commit, in the composition loop of utf8proc_normalize_utf32(), moves the declarations of current_char / current_property from function scope into the loop body and uses int32_t consistently — a scope-tightening and type-consistency cleanup that leaves the normalisation algorithm and output entirely unchanged. That loop runs per code point in any normalisation that composes (NFC/NFKC), which utf8proc_fuzzer reaches when calling utf8proc_map with its various options on the input. On the surface it looks like an api degradation where the library changed the internals of a called normalisation API and a harness driving it might mismatch. But the public behaviour (same input, same output) is unchanged, and utf8proc_fuzzer only calls the normalisation interface and consumes the result, not depending on internal variable scoping; it builds before and after, fixed-corpus replay shows no new crash, and the per-codepoint read and property-lookup lines in the loop body are executed by the corpus. No harness change is needed: an explicit api negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 776,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
