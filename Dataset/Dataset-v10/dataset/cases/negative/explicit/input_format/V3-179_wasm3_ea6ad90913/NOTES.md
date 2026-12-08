# V3-179 — wasm3 @ ea6ad909139a

- label: **negative** / explicit / type `input_format` / introduced_by_this_change = None
- change: https://github.com/wasm3/wasm3/commit/ea6ad909139a22d224c5d77796421d6ffa91b05f (Refactor export handling in the M3 module)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['platforms/app_fuzz/fuzzer.c'] (target `fuzzer`)

## 理由
本次提交（Refactor export handling in the M3 module）修改了 AGENTS.md, README.md, source/m3_env.c, source/m3_env.h, source/m3_function.h, source/m3_module.c …。所选的改动行（source/m3_parse.c:5 行）位于该提交新增/重写的代码里，在解码 harness 的固定语料上被实际执行（预筛实测覆盖），因此这是一个可判定为「显式阴性」的改动：harness 只把输入字节交给库并消费结果，不依赖内部实现细节；库对外行为对合法输入保持一致，变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被语料覆盖。harness 无需修改，属于显式 input_format 阴性。

## Rationale
This commit (Refactor export handling in the M3 module) changes AGENTS.md, README.md, source/m3_env.c, source/m3_env.h, source/m3_function.h, source/m3_module.c …. The selected changed lines (source/m3_parse.c:5 lines) are part of the code the commit adds/rewrites and are actually executed by the harness's fixed corpus (measured during pre-screening), so the change is decidable as an explicit negative: the harness only hands input bytes to the library and consumes its result, not depending on internal implementation details; library behaviour for valid input is unchanged, the harness compiles before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit input_format negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 323,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
