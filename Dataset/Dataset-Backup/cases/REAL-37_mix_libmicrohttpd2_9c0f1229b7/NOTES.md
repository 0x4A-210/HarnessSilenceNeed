# REAL-37（原 WZ-20） — libmicrohttpd2 / fuzz_mhd2：daemon 从未启动，选项生效与拒绝都不可见

- 格子：`silent / preexisting / mix`（api + lifecycle）
- harness：`projects/libmicrohttpd2/fuzz_mhd2.cpp`（oss-fuzz `9c0f1229b7`，2026-11-11 快照）
- 库侧锚点：`dec4c5771e73c117905010705aebc9971198d134`（2026-10-30，只改 doxygen 注释）
- 证据级别：**B**（源码调用关系闭合，未构建、未跑覆盖率）
- **本条没有上游 H**：两条 blocker 在 2026-11-11 的快照里仍然存在，走的是「从库侧/代码反推」的路线，
  `gt_source = derived_from_upstream_diff`；`verification/harness_fix.diff` 是本批自写的参考修复，
  不是上游提交。这是与其余 19 条最大的不同，使用时注意。

## 这条在说什么

`fuzz_mhd2.cpp` 想测 daemon 的配置面：7 个 `MHD_DaemonOption`（poll 方式、绑定端口 + 地址族、默认超时、
连接内存上限、日志回调、随机熵、re-register）＋ 12 种 `get_info_fixed` ＋ 2 种 `get_info_dynamic`。

但它的整条生命周期是：

```
MHD_daemon_create(214) → set_option ×7 (179-206) → get_info_fixed(240) → get_info_dynamic(254) → destroy(257)
```

**没有 `MHD_daemon_start`**（全文 grep 0 命中）。

### blocker 1（lifecycle）：配置从未生效

MHD2 里 `set_option` 只做两件事：校验参数、把值抄进 `daemon->settings`。真正的“生效”在启动阶段：

- `daemon_start.c:423-707` 才读取 `bind_port` / `bind_sa` 并执行 `bind()`、`listen()`；
- 事件循环、工作线程、连接接纳同样在启动时建立。

所以每一轮都停在「配置已填、但从未启用」。更直接的证据是 `get_info`：未启动时
`net.listen.fd == MHD_INVALID_SOCKET`，`MHD_DAEMON_INFO_FIXED_LISTEN_SOCKET` 在
`daemon_get_info.c:126-133` 就返回 `MHD_SC_INFO_GET_TYPE_NOT_APPLICABLE`——
也就是说这个 harness 连“查询监听端口”这件事都没真正测到。

不崩、不泄漏、每轮返回 0，覆盖率数字也不为零（全是校验代码的边），所以没人会去修。

### blocker 2（api）：返回值全丢

`daemon_configuration` 里 7 次 `MHD_daemon_set_option` 全部丢弃返回值（6 处裸调用 + 1 处 `(void)`）。
该宏展开是 `MHD_daemon_set_options(daemon, option, 1)`（`microhttpd2.h:5170`），返回 `MHD_StatusCode`。
库侧至少有两条静默失败：

- `daemon_set_options.c:28-29`：daemon 已启动 → `MHD_SC_TOO_LATE`；
- `daemon_set_options.c:281-295`：`RANDOM_ENTROPY` 在 `v_buf_size == 0` 时整段跳过，不报错也不设置，
  而 harness 传的是 0..32 字节。

后果是「选项已生效」和「选项被拒后保持默认」在 harness 里完全不可区分。

### 为什么是 mix

两条 blocker 独立：补上 `start` 不会让返回值检查自动成立；反过来，检查了返回值也仍然没有 `start`。
更糟的是二者会叠加——只补 `start` 的话，后面 2..12 轮 `set_option` 会全部返回 `TOO_LATE` 并被继续忽略，
循环里的 `get_info` 还是在测默认值。

## 取证依据

| 事实 | 位置 |
| --- | --- |
| harness 无 `MHD_daemon_start` | `fuzz_mhd2.cpp` 全文 |
| 7 次 set_option 丢弃返回值 | `fuzz_mhd2.cpp:179,188,191,194,197,203,206` |
| 选项在启动时才被读取 | `daemon_start.c:423-707` |
| 未启动时 LISTEN_SOCKET 不可得 | `daemon_get_info.c:126-133` |
| 启动后 set 返回 TOO_LATE | `daemon_set_options.c:28-29` |
| size==0 的 RANDOM_ENTROPY 是 no-op | `daemon_set_options.c:281-295` |
| 对照组：同项目 `fuzz_daemon.cpp` 显式 start | `fuzz_daemon.cpp` `LLVMFuzzerInitialize` |

## 参考修复做了什么

`verification/harness_fix.diff`：

1. `daemon_configuration` 改为返回 `bool`，每次 `set_option` 检查 `MHD_SC_OK`，失败即返回 `false`；
2. `fuzz_daemon_lifecycle` 改成 **配置一次 → `MHD_daemon_start` → 查询 → 销毁**，start 失败也走销毁返回；
3. 两个查询循环里不再重复调用 `daemon_configuration`——启动之后 `set_option` 必然返回 `MHD_SC_TOO_LATE`，
   原来那种「边配边查」的写法在正确的启动顺序下会整体空转。

补丁已用 `git apply --check` 验证可干净应用到快照版 `fuzz_mhd2.cpp`。

## 探针实测（2026-12-03 补强）

`verification/probe.c` 链接**真实构建**的 `libmicrohttpd2.so.0.0.0`（WSL / gcc，in-tree
`configure && make -j4`），对同一个库跑两种使用方式，各 6 个断言：

| # | 断言 | 旧路径（不 start） | 参考修复（start） |
| --- | --- | --- | --- |
| 1 | `MHD_daemon_start == MHD_SC_OK` | MISS | HIT |
| 2 | `LISTEN_SOCKET` 查询 `== MHD_SC_OK` | MISS | HIT |
| 3 | listen socket 是有效 fd | MISS（fd=-1） | HIT（fd=4） |
| 4 | `BIND_PORT` 查询返回真实端口 | MISS（0） | HIT（38163） |
| 5 | 该端口处于 LISTEN 状态（`/proc/net/tcp` st==0A） | MISS | HIT |
| 6 | 启动后 `set_option == MHD_SC_TOO_LATE` | MISS | HIT |
| | **合计** | **0/6** | **6/6** |

两个要点：

- **静默的定量证据**：旧路径 6 个目标断言全落空，但进程 rc=0、无 abort、无泄漏报告。
  这就是「不崩不报错、目标路径不可达」的可观测形式。
- **为什么不用 `connect()` 成功当判据**：WSL 下 `connect(AF_INET, 127.0.0.1:38163)` 返回
  `ECONNREFUSED`（errno=111），但同一端口在内核 `/proc/net/tcp` 中明确处于 `LISTEN(0A)`，
  且 `getsockname(fd)` 与 `BIND_PORT` 查询一致。这是 WSL 网络栈的干扰，不是库没在监听；
  故以 LISTEN 状态为准。该现象已记入 `label.json` 的 `verification.probe.note`。

复现：

```bash
# 1) 构建库（in-tree；out-of-tree 会因 options-generator 用相对路径读 d_options.rec 失败）
cd /tmp/mhd2src && ./configure --enable-md5=builtin --enable-sha256=builtin \
  --enable-sha512-256=builtin --enable-messages --disable-examples --disable-https --disable-doc \
  && make -j4
# 2) 编译并运行探针
wsl -d Ubuntu -e bash verification/probe.sh     # 输出见 verification/probe.log
```

## 没做什么

- 没在 OSS-Fuzz 容器里整包构建（需要 libFuzzer 与 build.sh 的完整依赖），因此等级仍是 **B**。
- 没跑 `-fprofile-instr-generate` 的行覆盖对照。若升 A：用同一 corpus 跑前后两版，
  比较 `daemon_start.c` 与 `daemon_get_info.c` 早退分支的命中行数。

## 与其他样本的关系

- WZ-18 用的是 `fuzz_connection.cpp`，记的是「输入不含请求行 → POST 解析不可达」，与本条不同 harness、不同 blocker。
- WZ-15 用的是 `fuzz_daemon_connection.cpp`，记的是编译期声明缺失 + 链接配置，也与本条无关。
- 三条都落在 libmicrohttpd2，是因为这是目前唯一「库侧历史可完整访问 + harness 可逐行读到」的项目。
