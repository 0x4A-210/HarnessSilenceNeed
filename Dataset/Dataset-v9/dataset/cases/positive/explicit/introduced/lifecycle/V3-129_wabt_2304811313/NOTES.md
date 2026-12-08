# V3-129 — wabt @ 2304811313bc

- label: **positive** / explicit / type `lifecycle` / introduced_by_this_change = True
- change: https://github.com/WebAssembly/wabt/commit/2304811313bc496fe49054181693c518dbfef4d6 (Remove wasm-decompile (#2769))
- origin: real_commit; route: ossfuzz_signal; gt: counterfactual_fix
- harness: oss ['projects/wabt/read_binary_ir_fuzzer.cc'] (target `read_binary_ir_fuzzer`)

## 理由
本次提交 M（23048113，Remove wasm-decompile）从 wabt 中整体移除了 wasm-decompile 子系统：删除 include/wabt/decompiler.h 及其配套头、src/decompiler.cc、工具入口 src/tools/wasm-decompile.cc，以及公开的类型/函数 wabt::Decompile、wabt::DecompileOptions。这是一套独立的『模块反编译』处理流程（构造 module → 配置 DecompileOptions → 运行 Decompile）在其生命周期内被整体删除。wabt 的 oss-fuzz harness read_binary_ir_fuzzer.cc 自加入起就 include wabt/decompiler.h 并在解析二进制 IR 之后调用 wabt::Decompile(module, decompile_options)，因此 h(M^1)×lib(M) 编译失败（wabt/decompiler.h 不存在、Decompile 已删），不产出该 fuzzer；h(M^1)×lib(M^1) 正常构建。维护者随后在同日的 oss-fuzz H（98881ca1，wabt: Remove wasm-decompile usage）删掉 harness 里的 decompiler include 与 Decompile 调用，恢复构建。本样本为本次提交真实引入、可通过编译失败显著暴露的 lifecycle 阳性。

## Rationale
Commit M (23048113, 'Remove wasm-decompile') removes the wasm-decompile subsystem from wabt wholesale: it deletes include/wabt/decompiler.h and its companion headers, src/decompiler.cc, the tool entry point src/tools/wasm-decompile.cc, and the public types/functions wabt::Decompile and wabt::DecompileOptions. This is an entire 'module decompile' processing flow (construct module -> configure DecompileOptions -> run Decompile) removed across its lifecycle. wabt's oss-fuzz harness read_binary_ir_fuzzer.cc has, since it was added, included wabt/decompiler.h and called wabt::Decompile(module, decompile_options) after parsing binary IR, so h(M^1) x lib(M) fails to compile (wabt/decompiler.h is gone, Decompile is deleted) and that fuzzer is not produced, while h(M^1) x lib(M^1) builds. The maintainer then removed the decompiler include and Decompile call from the harness in the same-day oss-fuzz H (98881ca1, 'wabt: Remove wasm-decompile usage'), restoring the build. An introduced lifecycle positive surfaced by a compile failure.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "fail",
  "h(fix) x lib(M)": "ok"
 },
 "explicit_signal": "compile_failure"
}
```
