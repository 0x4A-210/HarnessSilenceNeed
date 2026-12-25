# V3-83 — wasm3 @ 625046b2ef1e

- label: **positive** / explicit / type `lifecycle` / introduced_by_this_change = True
- change: https://github.com/wasm3/wasm3/commit/625046b2ef1e6e2e06715315e0eb344dc6815051 (Implement resource caps)
- origin: real_commit_lib_hunks_only; route: historical_harness_fix; gt: oss_fuzz_fix
- harness: intree ['platforms/app_fuzz/fuzzer.c'] (target `fuzzer`)

## 理由
旧 harness 调用 m3_SetGasLimit，新库提供 m3_SetResourceLimit。已有矩阵记录旧 harness 搭配父版本构建成功，搭配新库失败，支持本次引入的显式阳性。所附矩阵没有修复版构建结果，所附 diff 也无法证明上游已修复该 harness。

## Rationale
The old harness calls m3_SetGasLimit. The new library declares m3_SetResourceLimit instead. The recorded build passes with the parent library and fails with the changed library. The supplied matrix has no repaired-harness build. The supplied diff does not establish an upstream harness repair.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "fail"
 },
 "explicit_signal": "compile_failure"
}
```
