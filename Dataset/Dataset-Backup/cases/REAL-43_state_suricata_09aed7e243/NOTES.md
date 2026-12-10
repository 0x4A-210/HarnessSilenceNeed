# REAL-43（原 WZ-28） · suricata (`silent / introduced / state`)

## 1. M 是什么
- **仓库**：`OISF/suricata`
- **提交 M**：`d8ddef4c1485004cfb24d0e4b1c490f185bedc92`（2025-03-07，`detect: delay tx cleanup in some edge case`，Ticket 7552）
- **父提交 M^1**：`d74bc774b75bcca613e5f48d907a425c3b46056a`
- **patch-id**：`f6ba421e89175b623fd39bc2e9e5d142fa22d82f`
- **库侧变化**：在 `src/app-layer-parser.c` 的 `AppLayerParserTransactionsCleanup()` 中，把跳过事务释放的判断条件从 `f->sgh_toserver != NULL` / `f->sgh_toclient != NULL` 收紧为 `(f->sgh_toserver != NULL || (f->flags & FLOW_SGH_TOSERVER) == 0)` 与 `(f->sgh_toclient != NULL || (f->flags & FLOW_SGH_TOCLIENT) == 0)`。同时仅同步更新了 3 个单元测试（`HTPParserTest25`/`IkeParserTest`/`SMBParserTxCleanupTest`），遗漏了 `fuzz_applayerparserparse.c`。

## 2. H 改了什么
- **上游修复 H**：`09aed7e243127741721bd3e490c73d344234b17a`（2025-03-24，晚于 M 17 天，`fuzz: set flow flags as in Suricata`，提交信息明确标注 `Fixes: d8ddef4c1485`）
- **受影响 harness**：`src/tests/fuzz/fuzz_applayerparserparse.c`（`h(M^1)` 与 `h(H^1)` 逐字节完全一致）
- **最小修复**（+1 / -1 行）：将 `f->flags |= FLOW_IPV4;` 改为 `f->flags |= FLOW_IPV4 | FLOW_SGH_TOCLIENT | FLOW_SGH_TOSERVER;`，为构造的 `Flow *f` 补上“检测引擎已完成 SGH 状态评估”的先决状态标志。

## 3. 为什么归 `silent / introduced / state`
- **`need_visibility = silent`**：旧 harness 在 M 上完全通过编译、运行不崩不报错也不报泄漏（单轮结束时 `FlowFree(f)` 会释放整条流），但在 `AppLayerParserTransactionsCleanup()` 内因 `FLOW_SGH_TOSERVER`/`FLOW_SGH_TOCLIENT` 未置位而恒设 `tx_skipped = true`，导致解析过程中的事务清理路径（`StateTransactionFree`）静默不可达（M4 前置条件短路）。
- **`introduced_by_this_change = true`**：在 `M^1` 上，`f->sgh_toserver == NULL && f->sgh_toclient == NULL` 使跳过分支不成立，`StateTransactionFree` 正常执行；在 `M` 上才新增 `(f->flags & FLOW_SGH_*) == 0` 门禁，导致其静默短路。
- **`degradation_type = state`**：按判定优先级排除：`FLOW_SGH_TOSERVER`/`FLOW_SGH_TOCLIENT` 不是构建或运行期配置开关（`configuration`），而是 Suricata 检测引擎在流生命周期中动态写入 `Flow` 对象的运行态标志（表明 SGH 查找已执行）；无签名/属性变更（`api`），无缺失的初始化/析构函数调用（`lifecycle`），所有调用均已存在，唯独 `Flow *f` 缺少 M 新要求的运行期先决状态，属典型 `state`。

## 4. 证据是什么
- 真实上游库侧提交 M（`d8ddef4c1485`）与真实上游修复 H（`09aed7e24312`，明确 `Fixes: d8ddef4c1485`）。
- `input/change.diff` 对 `M^1` 执行 `git apply --check -C1` 通过，`git patch-id --stable` 非空。
- `verification/harness_fix.diff` 对 `h(H)` 反向应用与 `input/harness/.../fuzz_applayerparserparse.c`（且等于 `h(M^1)`）逐字节一致。
- 四象限 `gcc -O2` 探针（`verification/probe.c` / `verification/probe.log`）：
  - `[M_PARENT_OLD]`：`tx_cleanup_freed=1 harness_exit=0`
  - `[M_OLD]`：`tx_cleanup_freed=0 harness_exit=0`（静默跳过）
  - `[M_FIXED]`：`tx_cleanup_freed=1 harness_exit=0`
  - `[M_PARENT_FIXED]`：`tx_cleanup_freed=1 harness_exit=0`

## 5. 没做什么（budget_note）
- `evidence_level = B`：探针忠实抽取 `M^1`（`d74bc774b7`）与 `M`（`d8ddef4c1485`）的 `AppLayerParserTransactionsCleanup()` 状态守卫并用 `gcc -O2` 实测四象限可达性，未在完整 Rust/C 环境下编译全量 Suricata 与 `fuzz_applayerparserparse`。如需升至 A 级，可在 OSS-Fuzz `suricata` 镜像中分别 checkout `d74bc774b7` 与 `d8ddef4c1485` 采集 `AppLayerParserTransactionsCleanup` → `StateTransactionFree` 的覆盖率差异。
