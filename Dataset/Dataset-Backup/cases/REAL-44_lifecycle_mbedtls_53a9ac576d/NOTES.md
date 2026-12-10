# REAL-44（原 WZ-29）: `mbedtls` (`silent` / `introduced` / `lifecycle`)

- **Project**: `Mbed-TLS/mbedtls` (OSS-Fuzz target `usepsa-fuzz_privkey`, built with `scripts/config.py set MBEDTLS_USE_PSA_CRYPTO` per `oss-fuzz/projects/mbedtls/build.sh`)
- **Cell**: `degradation_type = lifecycle`, `need_visibility = silent`, `introduced_by_this_change = true`
- **Library commit `M`**: `34f6755b34f103cafb1e7f6e9977ae51e6f7469b` (2023-04-03, `pkparse: add new function for deriving public key from private using PSA`, merged via PR #7392 `b16a50eeabe1058587c0e5f9590d14582d2a718b` on 2023-04-11; `M^1 = f2866640696aad6e4be6f5124386a78e01fdd066`; `patch_id = 055d1a76f7ea3500c4d3b6cf550e0d076229eda2`)
- **Harness fix `H`**: `53a9ac576d045652f4dc216047229e1c2491b9b3` (2023-04-28, Merge PR #7443 `Init PSA in ssl and x509 programs`, containing `774f9debf290e80a05e7dc6d59e12a7538fbfd74` `Init PSA in fuzz programs` and `758aef60c59a9811cd96117dd7c67582e093b946` `Add guards for mbedtls_psa_crypto_free()`; `gt_source = upstream_repo`)
- **Harness file**: `programs/fuzz/fuzz_privkey.c` (created 2019-06-27 in `48f35f50bf`, unchanged between `M^1` and `H^1`)

---

## 1. 为什么它是正样本（`M` 引入的真实退化）？

在 OSS-Fuzz 的 `mbedtls` 构建脚本（`projects/mbedtls/build.sh`）中，构建了启用 `MBEDTLS_USE_PSA_CRYPTO` 的 `usepsa-fuzz_privkey` 目标。
- 在 `M^1`（`f28666406`）上，`library/pkparse.c` 中的 `pk_parse_key_sec1_der()` 在解析省略了可选 `[1] publicKey` 字段的 SEC1 EC 私钥（`!pubkey_done`）时，调用传统加密接口 `mbedtls_ecp_mul()` 从私钥推导公钥，不需要 PSA 子系统初始化；`fuzz_privkey.c` 无需调用 `psa_crypto_init()` 即可返回 `ret == 0` 并进入 `if (ret == 0)` 后的密钥检查与曲线验证逻辑。
- 在 `M`（`34f6755b3`）中，`pk_parse_key_sec1_der()` 在 `MBEDTLS_USE_PSA_CRYPTO` 启用时将 `mbedtls_ecp_mul()` 替换为新函数 `pk_derive_public_key()`，内部调用 `psa_import_key()` → `psa_export_public_key()` → `psa_destroy_key()`。`M` 同步为单元测试 `tests/suites/test_suite_pkparse.function` 补充了 `PSA_INIT()`/`PSA_DONE()`，但未更新 `programs/fuzz/fuzz_privkey.c`。
- 结果：在 `M` 上，旧 harness 未调用 `psa_crypto_init()`，导致 `psa_import_key()` 返回 `PSA_ERROR_BAD_STATE`，`pk_derive_public_key()` 返回 `MBEDTLS_ERR_PK_HW_ACCEL_FAILED` / 经 `pk_parse_key_sec1_der()` 包装为 `-0x3D00`（`MBEDTLS_ERR_PK_KEY_INVALID_FORMAT`），`if (ret == 0)` 分支被彻底跳过。

## 2. 为什么属于 `silent`（而非 `explicit`）？

- **编译与运行均无错误**：`programs/fuzz/fuzz_privkey.c` 在 `M` 上可零警告干净编译。
- **静默提前返回（M3）**：`mbedtls_pk_parse_key()` 返回 `-0x3D00` 后，harness 不打印任何日志、不触发 `abort()` 或 sanitizer 报错，直接跳过 `if (ret == 0)` 的后续 EC 密钥检查逻辑，调用 `mbedtls_pk_free(&pk)` 并以 `return 0` 正常退出。

## 3. 为什么归类为 `lifecycle`（而非 `api` / `state` / `configuration`）？

- **不是 `configuration`**：`MBEDTLS_USE_PSA_CRYPTO` 是既有构建配置，`M` 并未新增或变更配置宏/编译开关。
- **不是 `api`**：`mbedtls_pk_parse_key()` 的函数签名、参数与调用方式均未改变。
- **确为 `lifecycle`**：`M` 为 `pk_parse_key_sec1_der()` 的执行路径引入了新的**子系统生命周期前置/后置契约**——调用方必须在解析前调用 `psa_crypto_init()` 初始化全局 PSA Crypto 子系统，并在退出时调用 `mbedtls_psa_crypto_free()` 释放资源。

## 4. 实测验证结果（Evidence Level A：真实编译双版本静态库四象限探针）

直接编译 `M^1`（`f28666406`）与 `M`（`34f6755b3`）两个版本的真实 `libmbedcrypto.a`（均执行 `scripts/config.py set MBEDTLS_USE_PSA_CRYPTO`，与 OSS-Fuzz `usepsa-fuzz_privkey` 完全一致），链接 `verification/probe.c` 并喂入合法的无 `[1] publicKey` 字段的 SEC1 `secp256r1` EC 私钥 DER，运行四象限探针（见 `verification/probe.log`）：

```text
M_PREV_OLD   harness_exit=0 parse_ret=-0x0000 post_parse_reached=1
M_PREV_NEW   harness_exit=0 parse_ret=-0x0000 post_parse_reached=1
M_CURR_OLD   harness_exit=0 parse_ret=-0x3d00 post_parse_reached=0
M_CURR_NEW   harness_exit=0 parse_ret=-0x0000 post_parse_reached=1
```

四象限完全吻合：`M_CURR_OLD` 保持 `harness_exit=0`（silent），但 `parse_ret=-0x3d00`（`MBEDTLS_ERR_PK_KEY_INVALID_FORMAT`）且 `post_parse_reached=0`；加上 `H` 的 `psa_crypto_init()` / `mbedtls_psa_crypto_free()` 后，`M_CURR_NEW` 恢复 `parse_ret=0` 且 `post_parse_reached=1`。

## 5. `budget_note`（最小上下文与提示词预算说明）

- `input/change.diff` 仅修改 2 个文件（`library/pkparse.c` +75/-5，`tests/suites/test_suite_pkparse.function` +5/-0），diff 极短，且测试文件中的 `PSA_INIT()`/`PSA_DONE()` 直接给出清晰的生命周期线索。
- `input/harness/programs/fuzz/fuzz_privkey.c` 仅 93 行，完整放入上下文无压力。
- 无需额外外部依赖文件即可从 `change.diff` 与 `fuzz_privkey.c` 推出在 `MBEDTLS_USE_PSA_CRYPTO` 条件编译块内补充 `psa_crypto_init()` 与 `mbedtls_psa_crypto_free()` 的修复方案。
