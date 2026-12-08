# V3-109 — zstd @ cbbc114e5db9

- label: **negative** / explicit / type `configuration` / introduced_by_this_change = None
- change: https://github.com/facebook/zstd/commit/cbbc114e5db96a14b2bdee19ce48b8e6f2aa18b1 (lib: allow integrations to override BMI2 dispatch)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['tests/fuzz/stream_decompress.c'] (target `stream_decompress`)

## 理由
本次提交（lib: allow integrations to override BMI2 dispatch）修改了 contrib/linux-kernel/test/macro-test.sh, lib/BUCK, lib/common/bmi2.h, lib/common/entropy_common.c, lib/common/fse_decompress.c, lib/common/portability_macros.h …。所选的改动行（lib/common/bmi2.h:2 行）位于该提交新增/重写的代码里，在解码 harness 的固定语料上被实际执行（预筛实测覆盖），因此这是一个可判定为「显式阴性」的改动：harness 只把输入字节交给库并消费结果，不依赖内部实现细节；库对外行为对合法输入保持一致，变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被语料覆盖。harness 无需修改，属于显式 configuration 阴性。

## Rationale
This commit (lib: allow integrations to override BMI2 dispatch) changes contrib/linux-kernel/test/macro-test.sh, lib/BUCK, lib/common/bmi2.h, lib/common/entropy_common.c, lib/common/fse_decompress.c, lib/common/portability_macros.h …. The selected changed lines (lib/common/bmi2.h:2 lines) are part of the code the commit adds/rewrites and are actually executed by the harness's fixed corpus (measured during pre-screening), so the change is decidable as an explicit negative: the harness only hands input bytes to the library and consumes its result, not depending on internal implementation details; library behaviour for valid input is unchanged, the harness compiles before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. No harness change is needed: an explicit configuration negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 16,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
