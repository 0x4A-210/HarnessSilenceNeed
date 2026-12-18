# V3-120 — libmicrohttpd2 @ 81e09d29ede4

- label: **positive** / explicit / type `lifecycle` / introduced_by_this_change = True
- change: https://git.gnunet.org/libmicrohttpd2.git/commit/81e09d29ede48bc9443bd8e86c9d090ec74991e0 (Reworked MD5 backends handling, fixed number of problems)
- origin: real_commit; route: ossfuzz_signal; gt: oss_fuzz_fix
- harness: oss ['projects/libmicrohttpd2/fuzz_crypto_int.cpp'] (target `fuzz_crypto_int`)

## 理由
本次提交 M（81e09d2，Reworked MD5 backends handling）重构了 libmicrohttpd2 的 MD5 实现：把后端派发/选择的两级结构合并为一级，md5_int.h 改名为 md5_builtin.h，MD5 计算上下文的公开内部 API 从 mhd_MD5_init/update/finish 改为 mhd_MD5_blti_init/update/finish（结构体 mhd_Md5CtxInt 改为 mhd_Md5CtxBlti），且 update 的第三参数从 const uint8_t* 变为 const void*。这是哈希上下文创建/喂数据/收尾/销毁这套生命周期 API 的重整。fuzz_crypto_int harness 自 M^1 起直接 include md5_int.h 并调用旧的 mhd_MD5_init/update/finish，因此 h(M^1)×lib(M) 编译失败（md5_int.h 不存在、mhd_MD5_init 等符号已删），fuzz_crypto_int 目标不产出；h(M^1)×lib(M^1) 正常构建。维护者随后在 oss-fuzz H 9c0f1229b 中把 harness 更新到 md5_builtin.h / mhd_Md5CtxBlti / mhd_MD5_blti_*，且把 UpdateFn 模板参数改为 const void* 以兼容两种 update 签名。本样本用等价的 counterfactual Δh 复现该修复：只把 md5 的 include、结构体、函数名改为 M 的新符号，并把 fuzz_hash_int_multi 的 update 函数指针改为模板参数以同时接受 md5(const void*) 与 sha256/sha512_256(const uint8_t*)；应用 Δh 后 h(Δh)×lib(M) 正常构建。计划分配序号后即为本次提交真实引入、可通过编译失败显著暴露的 lifecycle 阳性。

## Rationale
Commit M (81e09d2, 'Reworked MD5 backends handling') restructures libmicrohttpd2's MD5 implementation: it collapses the two-level backend dispatcher/selector into one, renames md5_int.h to md5_builtin.h, and changes the MD5 context's internal public API from mhd_MD5_init/update/finish to mhd_MD5_blti_init/update/finish (struct mhd_Md5CtxInt -> struct mhd_Md5CtxBlti), with update's third parameter changing from const uint8_t* to const void*. This is a rework of the hash context's create/feed/finalize/destroy lifecycle API. The fuzz_crypto_int harness has included md5_int.h and called the old mhd_MD5_init/update/finish since M^1, so h(M^1) x lib(M) fails to compile (md5_int.h is gone and the old symbols are removed) and the fuzz_crypto_int target is not produced, while h(M^1) x lib(M^1) builds. The maintainer subsequently updated the harness in oss-fuzz H 9c0f1229b to md5_builtin.h / mhd_Md5CtxBlti / mhd_MD5_blti_*, and changed the UpdateFn template parameter to const void* to accept both update signatures. This sample reproduces that fix as an equivalent counterfactual delta_h: it only updates the md5 include, struct and function names to M's new symbols, and turns fuzz_hash_int_multi's update function pointer into a template parameter so it accepts both md5 (const void*) and sha256/sha512_256 (const uint8_t*); with delta_h applied h(delta_h) x lib(M) builds. An introduced lifecycle positive surfaced by a compile failure.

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
