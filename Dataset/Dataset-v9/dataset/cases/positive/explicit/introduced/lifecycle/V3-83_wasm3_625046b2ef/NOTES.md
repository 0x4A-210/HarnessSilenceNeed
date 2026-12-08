# V3-83 — wasm3 @ 625046b2ef1e

- label: **positive** / explicit / type `lifecycle` / introduced_by_this_change = True
- change: https://github.com/wasm3/wasm3/commit/625046b2ef1e6e2e06715315e0eb344dc6815051 (Implement resource caps)
- origin: real_commit_lib_hunks_only; route: historical_harness_fix; gt: oss_fuzz_fix
- harness: intree ['platforms/app_fuzz/fuzzer.c'] (target `fuzzer`)

## 理由
本次提交(wasm3 M 625046b2ef)移除了公开接口 m3_SetGasLimit(runtime,double),把 runtime 的 gas/资源上限改为通过新的 M3ResourceLimit 表(c_m3Limit_GasUnits 等)与资源上限 API 设置。这是库改变了『资源/gas 上限的设定与运行生命周期』这一契约:旧 harness 在 fuzzer.c 里调用 m3_SetGasLimit(runtime, d_m3FuzzGasLimit),而该符号在 M 处已不存在,故 h(M^1) x lib(M) 编译/链接失败(M 是耦合提交,同时把 harness 改成用 M3ResourceLimit,故 h(M) x lib(M) 恢复)。实测编译+链接矩阵:h(M^1)xlib(M^1)=ok、h(M^1)xlib(M)=fail(fuzzer 未产出)、h(M)xlib(M)=ok。属于本次引入、由库改变 gas/资源上限生命周期 API 而导致旧 harness 无法构建的显式 lifecycle 阳性。

## Rationale
This commit (wasm3 M 625046b2ef) removes the public m3_SetGasLimit(runtime,double) API and replaces the runtime gas/resource cap with the new M3ResourceLimit table (c_m3Limit_GasUnits, ...) and resource-limit API. The library changed the contract by which gas/resource limits are set over a runtime's lifecycle: the M^1 harness calls m3_SetGasLimit(runtime, d_m3FuzzGasLimit) in fuzzer.c, but that symbol no longer exists at M, so h(M^1) x lib(M) fails to build (M is a coupled commit that also rewrites the harness to use M3ResourceLimit, so h(M) x lib(M) builds). Measured compile+link matrix: h(M^1)xlib(M^1)=ok, h(M^1)xlib(M)=fail (fuzzer not produced), h(M)xlib(M)=ok. An explicit lifecycle positive introduced by M, caused by the library changing the gas/resource-limit lifecycle API so the old harness can no longer build.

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
