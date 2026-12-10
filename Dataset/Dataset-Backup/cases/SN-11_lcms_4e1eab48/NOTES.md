# SN-11 — lcms @ 4e1eab489d63

- label: **positive** / explicit / type `lifecycle` / introduced_by_this_change = false
- gt_source: `historical_fix`
- M: `4e1eab489d6352fd6488456b1cbfef6f4128f1e8`
- M^1: `dd70fa56d87af10b096ec2013019158cbd65727d`
- H: `9f7c64a58e400b023149593ed3161d43b819d4ef`
- harness rev (H^1): `4ee2f7cc480af040caea2462bee650d7e0e5728a`
- source: `input/source/` = 316 files; `change.diff` = M^1→M
- harness target: `cms_transform_extended_fuzzer`

## 退化原因

lcms 旧 extended-transform fuzzer 创建 cmsContext 后不 `cmsDeleteContext()`；在 ASan/LSan 下每个输入都以泄漏崩溃结束，M 的 softproofing 边界检查无法在干净的 context 生命周期下验证。H `9f7c64a5` 在正常/错误路径都补上 `cmsDeleteContext`；缺口在 M^1 已存在。

## 证据

- M 4e1eab48 adds an OOB check in cmsCreateExtendedTransform (cmsxform.c:1159-1163)
- H^1 cms_transform_extended_fuzzer creates a cmsContext and never calls cmsDeleteContext
- H 9f7c64a5 adds cmsDeleteContext on both paths; leak detection turns the pre-existing harness leak into an explicit runtime crash

## 链接

- M: https://github.com/mm2/Little-CMS/commit/4e1eab489d6352fd6488456b1cbfef6f4128f1e8
- H: https://github.com/google/oss-fuzz/commit/9f7c64a58e400b023149593ed3161d43b819d4ef

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `4ee2f7cc480a`（H^1）。
- `verification/` 本轮为源码级核验，未做完整三格构建；显式信号为 LSan 泄漏崩溃。
