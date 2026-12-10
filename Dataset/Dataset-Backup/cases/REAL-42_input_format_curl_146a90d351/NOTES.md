# REAL-42（原 WZ-27） · curl (`silent / introduced / input_format`)

## 1. M 是什么
- **仓库**：`curl/curl`
- **提交 M**：`575afad2976e7ac7dc9bcee6a23d763477e92486`（2026-11-23，`openssl: remove the common name fallback`，Closes #23986）
- **父提交 M^1**：`71eead33701f0b9dc7679dd5fa7802959b26fe3a`
- **patch-id**：`ebad3deb14c53e1688961b5ea6b21cd7a7ef3d83`
- **库侧变化**：按 RFC 9525 删除了 `lib/vtls/openssl.c` 中 `ossl_verifyhost()` 的 Common Name (CN) 回退分支（删 73 行）。此前证书若无 `subjectAltName`（SAN）扩展，curl 会回退比对 Subject 中的 CN；变更后任何缺少匹配 SAN（`dNSName`/`iPAddress`）的证书一律返回 `CURLE_PEER_FAILED_VERIFICATION`（60）。所有公开函数签名与选项不变。

## 2. H 改了什么
- **上游修复 H**：`curl/curl-fuzzer` `146a90d351c9db90ccecc5eb054ca5eda4dfe51e`（2026-11-24，`tls: add subject alternative names to test certificates (#602)`）
- **受影响 harness**：`proto_fuzzer/tls_test_credentials.h`（mock TLS 服务端内嵌的测试证书 `kCertificatePem` 与 `kOcspLeafCertificatePem`）
- **最小修复**：为 mock TLS 服务端证书补上 X.509v3 `Subject Alternative Name: DNS:tls.test` 扩展，使 `ossl_verifyhost()` 在移除 CN 回退后仍能通过主机名校验。

## 3. 为什么归 `silent / introduced / input_format`
- **`need_visibility = silent`**：旧 harness 在 M 上完全通过编译、运行不崩不报错（M3/M4 静默机制：`curl_multi_perform()` 正常收到 `CURLE_PEER_FAILED_VERIFICATION` 后干净中止握手并 `return 0`），导致所有开启 `CURLOPT_SSL_VERIFYHOST=2` 的 TLS 握手后路径（HTTP/1.1、HTTP/2、HTTP/3、OCSP stapling、session cache/resumption）覆盖率归零。
- **`introduced_by_this_change = true`**：在 `M^1` 上，旧证书虽无 SAN，但凭 `CN = tls.test` 走 CN 回退通过校验（`verify_rc=0`）；在 `M` 上 CN 回退被移除，立刻变为 `verify_rc=60`。
- **`degradation_type = input_format`**：按判定优先级逐条排除：未修改构建/运行期配置项（`configuration`），未删改符号/签名/属性（`api`），未缺初始化/析构调用（`lifecycle`），非调用顺序或对象先决态缺失（`state`）；根因是 harness 构造并喂给库的结构化 X.509 证书输入缺少 M 新强制要求的结构化字段（`subjectAltName` 扩展），属于 `input_format`。

## 4. 证据是什么
- 真实上游库侧提交 M（`curl/curl` `575afad297`）与真实独立仓库 harness 修复 H（`curl/curl-fuzzer` `146a90d351`，仅隔 1 天）。
- `openssl x509 -noout -subject -ext subjectAltName` 实测确认：`old.pem` 仅有 `CN = tls.test`（无扩展），`new.pem` 新增 `X509v3 Subject Alternative Name: DNS:tls.test`。
- `input/change.diff` 对 `M^1` 执行 `git apply --check -C1` 通过，`git patch-id --stable` 非空。
- `verification/harness_fix.diff` 对 `h(H)` 反向应用后与 `input/harness/.../tls_test_credentials.h` 逐字节一致。
- 四象限真实 OpenSSL `libcrypto` 探针（`verification/probe.c` / `verification/probe.log`，`gcc -O2 -lcrypto`）：
  - `[M_PARENT_OLD]`：`verify_rc=0 post_handshake_reached=1 harness_exit=0`
  - `[M_OLD]`：`verify_rc=60 post_handshake_reached=0 harness_exit=0`（静默短路）
  - `[M_FIXED]`：`verify_rc=0 post_handshake_reached=1 harness_exit=0`
  - `[M_PARENT_FIXED]`：`verify_rc=0 post_handshake_reached=1 harness_exit=0`

## 5. 没做什么（budget_note）
- `evidence_level = B`：探针用系统 OpenSSL `libcrypto` 直接解析 `H^1`/`H` 的真实 PEM 证书，并按 `M^1`（`71eead33`）与 `M`（`575afad2`）的 `ossl_verifyhost()` 逻辑做四象限实测，未在 Docker 中全量编 `curl` + `curl-fuzzer`（含 protobuf/ngtcp2/OpenSSL 依赖）跑 `TestTlsServerCompletesVerifiedTransfer`。如需升至 A 级，可在 `curl-fuzzer` CI 容器中分别 checkout `curl` `71eead33` 与 `575afad2` 跑 `mock_server_test`。
