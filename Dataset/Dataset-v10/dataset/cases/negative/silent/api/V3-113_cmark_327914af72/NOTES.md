# V3-113 — cmark @ 327914af7257

- label: **negative** / silent / type `api` / introduced_by_this_change = None
- change: https://github.com/commonmark/cmark/commit/327914af72570b4861df7d9d75553e30ee1d39fb (Fix latex enumerate counter level inside bullet lists (#636))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/cmark-fuzz.c'] (target `cmark_fuzzer`)

## 理由
本次提交（Fix latex 渲染器在 bullet 列表内的 enumerate 计数层级）修改 cmark 的 src/latex.c。改动落在 markdown 解析/渲染的常规路径上：cmark_fuzzer 只把输入字节与固定配置交给公开入口，按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改；本次修正改变 cmark_render_latex 的枚举层级输出，属于公开 API 输出语义变化（api），归为隐式 api 阴性。

## Rationale
This commit (Fix latex enumerate counter level inside bullet lists) changes cmark's src/latex.c. The change lies on the ordinary markdown parse/render path: cmark_fuzzer only hands input bytes and a fixed configuration to the public entry points and consumes the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed. The fix changes the rendered output of cmark_render_latex, a public API output-semantics change (api); a silent api negative.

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
    "execs": 4031702,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 4024692,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 4215488,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```