# REAL-41（原 WZ-26） · systemd (`explicit / introduced / input_format`)

## 1. M 是什么
- **仓库**：`systemd/systemd`
- **提交 M**：`54d95d02e3fdcfda1041da7df04df82b0a63077b`（2022-01-24，`sd-dhcp-server: support packet from non-Ethernet interface`，Fixes #22217）
- **父提交 M^1**：`97fa338dceb8c59f9dd5047d327c819aca328e5c`
- **patch-id**：`776d437b284355179d5583d1c3160eed36898803`
- **库侧变化**：`dhcp_server_handle_message()` 移除了 `message->htype != ARPHRD_ETHER || message->hlen != ETHER_ADDR_LEN` 的入口早退门禁，并在 `ensure_sane_request()` 中新增了对输入报文缓冲区的**原地写回**（当 `message->hlen == 0 || memeqzero(message->chaddr, message->hlen)` 时，从 `req->client_id` 回填 `message->hlen` 和 `message->chaddr`）。函数签名 `dhcp_server_handle_message(sd_dhcp_server *server, DHCPMessage *message, size_t length)` 未变，因此旧 harness 仍可干净编译。

## 2. H 改了什么
- **上游修复 H**：`0590f1b58c3e78be23a366403ba2c571e4521d0a`（2022-01-24，`fuzz-dhcp-server: duplicate input data`）
- **受影响 harness**：`src/libsystemd-network/fuzz-dhcp-server.c`（含 ClusterFuzz 真实复现用例 `test/fuzz/fuzz-dhcp-server/clusterfuzz-testcase-minimized-fuzz-dhcp-server-4916534286352384`，243 字节）
- **最小修复**（+4 / -1 行）：用 `duped = memdup(data, size)` 为 `const uint8_t *data` 分配可写副本，并将 `(DHCPMessage*) duped` 传入 `dhcp_server_handle_message()`，避免直接把 fuzz 引擎的只读/常量输入缓冲区强转成可变指针。

## 3. 为什么归 `explicit / introduced / input_format`
- **`need_visibility = explicit`**：M 合并当天即被 OSS-Fuzz / ClusterFuzz 捕获（testcase `4916534286352384`），运行即触发 fuzz 引擎常量输入被覆写错误（`ERROR: libFuzzer: fuzz target overwrites its const input`）或只读输入页 `SIGSEGV`（`rc=139`）。
- **`introduced_by_this_change = true`**：在 `M^1` 上，`dhcp_server_handle_message()` 仅只读访问 `message`（对 `htype != ARPHRD_ETHER` 或 `hlen != 6` 直接返回 0，且 `ensure_sane_request()` 不写回 `message`）；在 `M` 上才首次对输入缓冲区执行原地写入。
- **`degradation_type = input_format`**：按判定优先级逐条排除：非配置项（`configuration`）、未删改符号/签名/属性（`api`）、无需插配初始化或析构调用（`lifecycle`）、无缺失先决运行态（`state`）；根因是「fuzz 原始字节 → 库输入缓冲区」的构造契约从只读借用变为需可变副本（buffer ownership / mutability mapping），落入 `input_format`。

## 4. 证据是什么
- 上游真实 `M`（`54d95d02e3`）与 `H`（`0590f1b58c`）以及 ClusterFuzz 最小化复现用例 `4916534286352384`。
- `input/change.diff` 对 `M^1` 的 `git apply --check -C1` 通过，`git patch-id --stable` 非空。
- `verification/harness_fix.diff` 对 `h(H)` 反向应用后与 `input/harness/.../fuzz-dhcp-server.c` 逐字节一致。
- 四象限本地探针（`verification/probe.c` / `verification/probe.log`，`gcc -O2`）：
  - `[M_PARENT_OLD]`：`ro_repro_rc=0 const_input_mutated=0`（PASS）
  - `[M_OLD]`：`ro_repro_rc=139 const_input_mutated=1`（CRASH：只读页 SIGSEGV + 常量输入被覆写）
  - `[M_FIXED]`：`ro_repro_rc=0 const_input_mutated=0`（PASS）
  - `[M_PARENT_FIXED]`：`ro_repro_rc=0 const_input_mutated=0`（PASS）

## 5. 没做什么（budget_note）
- `evidence_level = B`：探针是从 `M^1`（`97fa338dce`）与 `M`（`54d95d02e3`）的 `sd-dhcp-server.c` 忠实抽取 `dhcp_server_handle_message` + `ensure_sane_request` 入口与写回逻辑并用 `gcc -O2` + `mprotect(PROT_READ)` 实测，未在 Docker/Meson 环境中编全量 `systemd` 与 `libFuzzer`。如需升至 A 级，可在 OSS-Fuzz `systemd` 镜像中分别 checkout `97fa338dce` 与 `54d95d02e3` 跑 `fuzz-dhcp-server` 复现 `clusterfuzz-testcase-minimized-fuzz-dhcp-server-4916534286352384`。
- 注：在 `M`（`54d95d02e3`）与 `H`（`0590f1b58c`）之间有一笔 3 行中间提交 `c3da2e4732`（给 `DHCPLease` 补填 `htype/hlen`），`input/harness/.../fuzz-dhcp-server.c` 取 `H^1`（`c3da2e4732`）以保证与 `verification/harness_fix.diff` 逐字节可逆；该中间提交不影响 `data` 原地覆写机制。
