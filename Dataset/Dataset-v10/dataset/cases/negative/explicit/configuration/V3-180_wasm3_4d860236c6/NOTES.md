# V3-180 — wasm3 @ 4d860236c6a5

- label: **negative** / explicit / type `configuration` / introduced_by_this_change = None
- change: https://github.com/wasm3/wasm3/commit/4d860236c6a59db33d9a00c2c092e5e90fc58402 (Fix docs and d_m3EnableValidation flag)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['platforms/app_fuzz/fuzzer.c'] (target `fuzzer`)

## 理由
本次提交（Fix docs and d_m3EnableValidation flag）修改了 docs/Validation.md, docs/proposals/Gas, Metering.md, docs/proposals/Snapshots.md, source/m3_core.c。所选的改动行（source/m3_core.c:2 行）位于该提交新增/重写的代码里，在解码 harness 的固定语料上被实际执行（预筛实测覆盖），因此这是一个可判定为「显式阴性」的改动：harness 只把输入字节交给库并消费结果，不依赖内部实现细节；库对外行为对合法输入保持一致，变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被语料覆盖。harness 无需修改，属于显式 configuration 阴性。

## Rationale
This commit (Fix docs and d_m3EnableValidation flag) changes docs/Validation.md, docs/proposals/Gas, Metering.md, docs/proposals/Snapshots.md, source/m3_core.c. The selected changed lines (source/m3_core.c:2 lines) are part of the code the commit adds/rewrites and are actually executed by the harness's fixed corpus (measured during pre-screening), so the change is decidable as an explicit negative: the harness only hands input bytes to the library and consumes its result, not depending on internal implementation details; library behaviour for valid input is unchanged, the harness compiles before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit configuration negative.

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
