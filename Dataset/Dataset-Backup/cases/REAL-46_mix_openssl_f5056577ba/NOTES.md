# REAL-46（原 WZ-31） openssl · mix (`configuration` + `lifecycle`) · silent · introduced

- **格**：`silent / introduced / mix`（`mix_components: ["configuration", "lifecycle"]`）
- **项目**：`openssl`（`https://github.com/openssl/openssl.git`）
- **`gt_source`**：`derived_from_upstream_diff`
- **证据级别**：**A**（基于 MinGW-W64 GCC 8.1.0 真实编译 `M^1` 与 `M` 两套配置共计 3 份 `libcrypto.a` + `libssl.a` 与 `legacy.dll` 完成 5 象限 2×2 消融实测）

---

## 1. 上游变更 `M` 是什么

- **提交**：`f5056577ba08b3694aab2722eae1c97bf00acc80`（`2020-04-09`，非 merge 单次提交，`Move legacy ciphers into the legacy provider`，PR #11419）
- **父提交 `M^1`**：`cc45a884bd499e8b84de0c0133746591c3712f4c`
- **`patch_id`**：`7fcbf5993cdb8d0396cb6c6056e3b47eb2c829b0`
- **变更内容**（21 文件，`+307 / -194`）：
  1. **构建产物层（`configuration`）**：修改 `providers/implementations/ciphers/build.info` 与 `crypto/{bf,cast,des,idea,rc2,rc4,rc5,seed}/build.info`，将 DES、Blowfish、IDEA、CAST5、RC2、RC4、RC5、SEED 这 8 组传统对称密码实现从静态并入 `libcrypto.a` 的 `libimplementations.a` 移至 `providers/liblegacy.a`。根据 `providers/build.info`，当未传 `no-module` 时，`liblegacy.a` 只编入动态可加载模块 `providers/legacy.so`（Windows 为 `providers/legacy.dll`），从 `MODULESDIR` 加载；且在 `f5056577ba` 本身，`providers/implementations/ciphers/build.info` 将 `cipher_tdes_common.c` 同时放进了 `$TDES_1_GOAL`（`libimplementations.a`）与 `$DES_GOAL`（`liblegacy.a`），使 `Configure no-module` 直接报错 `cipher_tdes_common.o appears 2 times for the product libcrypto` 无法配置，必须采用动态模块部署方式。
  2. **Provider 生命周期层（`lifecycle`）**：修改 `providers/defltprov.c` 与 `providers/legacyprov.c`，将上述 8 组密码算法从自动激活的 `"default"` provider（`crypto/provider_predefined.c` 中 `is_fallback = 1`）迁出，仅注册到从不自动激活的 `"legacy"` provider（`is_fallback = 0`）。

---

## 2. 参考修复 `H` 改了什么（`verification/harness_fix.diff`）

既有 harness 早于 `M` 存在：`projects/openssl/build.sh` 取自 `google/oss-fuzz@5437679fbb`（`2017-11-01`，建于 `2016-12-16`）；`fuzz/server.c` 取自 `openssl@e5d4233fbd`（`2019-07-26`，建于 `2016-03-26`，在 `M^1` 与 `M` 上逐字节一致）。`verification/harness_fix.diff` 同步修复两处：

1. **`projects/openssl/build.sh`（Fix A，`configuration`）**：
   - 在 `./config ... no-shared ...` 行增加 `--prefix="$OUT" --libdir=lib`，使编译进 `libcrypto.a` 的 `MODULESDIR` 指向 `$OUT/lib/ossl-modules`；
   - 在拷贝 fuzzer 后新增 `mkdir -p "$OUT/lib/ossl-modules" && cp providers/legacy.so "$OUT/lib/ossl-modules/"`。
2. **`fuzz/server.c`（Fix B，`lifecycle`）**：
   - 引入 `<openssl/provider.h>`，新增静态句柄 `default_prov` 与 `legacy_prov`；
   - 在 `FuzzerInitialize()` 中调用 `OSSL_PROVIDER_load(NULL, "default")` 与 `OSSL_PROVIDER_load(NULL, "legacy")`；
   - 在 `FuzzerCleanup()` 中调用 `OSSL_PROVIDER_unload()` 释放两个 provider 句柄。

---

## 3. 为什么归属 `silent / introduced / mix`（含两阻塞独立性论证）

1. **`introduced_by_this_change = true`**：
   - `fuzz/server.c`（2016 年建立，2019-07-26 最后一次改于 `M` 之前）第 537–540 行显式设置 `SSL_CTX_set_min_proto_version(ctx, 0)` 与 `SSL_CTX_set_cipher_list(ctx, "ALL:eNULL:@SECLEVEL=0")`，`build.sh` 也显式开启 `enable-weak-ssl-ciphers enable-ssl3 enable-ssl3-method enable-rc5`。
   - 在 `M^1`（`cc45a884bd`）上，所有传统密码均在 `"default"` provider 且编译于 `libcrypto.a` 内部，`server` fuzzer 无需加载模块即可覆盖全部 7 组传统算法与 15 个对应 TLS 密码套件并正常协商 `RC4-SHA`。
2. **`need_visibility = silent`**：
   - 在 `M` 上编译零报错、运行时无任何 ASan/UBSan/LSan 告警或 `abort()`，返回 `exit=0`。
   - 原因是 `ssl/ssl_lib.c:5868-5870` 的 `ssl_evp_cipher_fetch()` 在 `ERR_set_mark()`/`ERR_pop_to_mark()` 保护下吞掉 `EVP_CIPHER_fetch()` 失败并返回 `NULL`，随后 `ssl/ssl_ciph.c:328-333` 的 `ssl_load_ciphers()` 静默置位 `disabled_enc_mask |= SSL_RC4 | SSL_DES | SSL_IDEA | SSL_SEED`，导致 `SSL_CTX_set_cipher_list(..., "ALL:eNULL:@SECLEVEL=0")` 静默剔除全部传统套件，TLS 握手静默走 Alert (`0x15`) 提前退出。
3. **`degradation_type = mix`（`["configuration", "lifecycle"]`，互不覆盖）**：
   - **仅修 `configuration`（Fix A，`M_CURR_FIX_A_ONLY`）**：`legacy.dll`/`.so` 虽已就位到 `MODULESDIR`，但 `fuzz/server.c` 从未调用 `OSSL_PROVIDER_load(NULL, "legacy")`，`"legacy"` provider 不被自动加载（`is_fallback=0`），传统算法仍全部不可用（`evp_legacy_hits=0/7`、`REACHABLE=0`）。
   - **仅修 `lifecycle`（Fix B，`M_CURR_FIX_B_ONLY`）**：`fuzz/server.c` 调用 `OSSL_PROVIDER_load(NULL, "legacy")`，但因 `build.sh` 未配置 `--prefix` 与部署 `providers/legacy.so` 到 `MODULESDIR`，加载返回 `NULL`，传统算法依然不可用（`legacy_prov=0`、`evp_legacy_hits=0/7`、`REACHABLE=0`）。
   - 必须同时应用 Fix A 与 Fix B（`M_CURR_FIX_BOTH`）才恢复 `legacy_prov=1`、`evp_legacy_hits=7/7`、`REACHABLE=1`。

---

## 4. 5 象限 2×2 消融实测证据（`verification/probe.log`）

使用 MinGW-W64 GCC 8.1.0 真实编译 3 套 OpenSSL 静态库（`build_prev_old`、`build_curr_oldcfg`、`build_curr_fixcfg` + `out_fixcfg/lib/ossl-modules/legacy.dll`），并在清空 `OPENSSL_MODULES` 环境变量下运行 `verification/probe.c`（向 `fuzz/server.c` 的 RSA 证书/私钥配置注入仅含 `RC4-SHA`/`IDEA-CBC-SHA`/`DES-CBC-SHA`/`SEED-CBC-SHA` 的 TLS 1.2 `ClientHello`）：

| 象限 | 库版本 | Fix A (`configuration`) | Fix B (`lifecycle`) | `legacy_prov` | `evp_legacy_hits` | `tls_legacy_ciphers` | `server_hello` / `negotiated` | `REACHABLE` | `exit` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `M_PREV_OLD` | `M^1` | 旧配置 | 旧代码 | `0`（内置于 default） | `7/7` | `15` | `1` / `RC4-SHA` (`0x16`) | **`1`** | `0` |
| `M_CURR_OLD` | `M` | 未修 | 未修 | `0` | `0/7` | `0` | `0` / `ALERT` (`0x15`) | **`0`** | `0` |
| `M_CURR_FIX_A_ONLY` | `M` | **已修** | 未修 | `0` | `0/7` | `0` | `0` / `ALERT` (`0x15`) | **`0`** | `0` |
| `M_CURR_FIX_B_ONLY` | `M` | 未修 | **已修** | `0` | `0/7` | `0` | `0` / `ALERT` (`0x15`) | **`0`** | `0` |
| `M_CURR_FIX_BOTH` | `M` | **已修** | **已修** | `1` | `7/7` | `15` | `1` / `RC4-SHA` (`0x16`) | **`1`** | `0` |

---

## 5. 未做事项（`budget_note`）

1. 本机验证在 Windows 11 + MinGW-W64 GCC 8.1.0（`mingw64 no-asm no-shared no-tests enable-weak-ssl-ciphers enable-ssl3 enable-ssl3-method enable-rc5`）上真实编译了 `M^1` 与 `M` 两版本全量 `libcrypto.a`、`libssl.a` 与 `providers/legacy.dll` 并跑通 5 象限探针。为绕过 Windows 环境限制仅做了三处纯工具链适配（均不改任何 OpenSSL C 源码）：`PERL5LIB` 提供 `Pod::Usage` 空桩、在生成 `Makefile` 中将 `ar` 参数改为 `@$@.rsp` 响应文件以绕过 Win32 32KB 命令行上限、以及在 `providers/legacy.def` 补全 `LIBRARY legacy.dll` 以完成 MinGW DLL 链接。
2. 未在 Linux OSS-Fuzz Docker 容器内使用 clang + libFuzzer 跑全量 `build.sh` 与语料库行覆盖率统计；参考修复中 `build.sh` 使用 Linux 模块扩展名 `providers/legacy.so`。
