# REAL-34（原 WZ-15） · libmicrohttpd2 · explicit / preexisting / mix（api + configuration）

## 一句话

`fuzz_daemon_connection` 调用了 MHD 的两个**内部**发送状态函数；库在 2025-12-09 的内部重构里把它们从
`mhd_send.h` 撤走改成 `static`，harness 没跟 → C++ 编译失败；就算补回声明，还得同时改构建配置
（同一编译器 + 关掉符号隐藏）才能链接上，所以是 api + configuration 双阻塞、同一个 H 一并清掉。

## 事实链

| 项 | 值 |
| --- | --- |
| M | `f994a286234c0bd8a0670cd1ae32ce0cff4e54fd`（2025-12-29，"Implemented externally added connections"） |
| M^1 | `a0d33195c944047f5d28a7878325d5f7973f3d19` |
| 声明撤走 | `4c39a988c3671e1a408958fa9ee07aa7b5c041db`（2025-12-09，"mhd_send: refactoring to use narrower type in internal functions"） |
| H | `bdaf4b657fff168322015bb4aa2c29976d5744e7`（#14659，2025-12-30） |
| patch_id | `a4d58327e7680527c5b02dcaaa6f23ed8b805b59` |

## Blocker 1（api）—— 内部符号的声明被撤走

`4c39a98` 的 `src/mhd2/mhd_send.h` hunk：

```diff
-MHD_INTERNAL bool
-mhd_connection_set_nodelay_state (struct MHD_Connection *connection,
-                                  bool nodelay_state)
-MHD_FN_PAR_NONNULL_ALL_;
...
-MHD_INTERNAL bool
-mhd_connection_set_cork_state (struct MHD_Connection *connection,
-                               bool cork_state)
```

同时 `mhd_send.c` 里的定义变成 `static`，首参收窄成 `struct mhd_ConnSocket *restrict sk`。
在 M^1 上 `git grep mhd_connection_set_nodelay_state -- src` 只命中 `mhd_send.c`（static 定义），
两个名字在任何头文件里都不存在。

而 H^1 的 harness（`input/harness/oss-fuzz/fuzz_daemon_connection.cpp`）是这样用的：

```cpp
extern "C" {
  #include "conn_tls_check.h"
  #include "mempool_funcs.h"
  #include "mhd_send.h"            // ← 声明已不在里面
  ...
}
...
case 4: {
  mhd_connection_set_nodelay_state(&connection, is_nodelay);
  break;
}
default: case 5: {
  mhd_connection_set_cork_state(&connection, is_cork);
  break;
}
```

C++ 下 → `error: use of undeclared identifier`。H 的修法是**删掉 case 4 与 case 5**（-10 行）。

## Blocker 2（configuration）—— 符号可见性 + 编译器不一致

harness 靠链接 MHD 静态库里的**内部**符号工作：

- 原 `build.sh` 用 `$CC` 编库、`$CXX` 链接 harness。两者对同一批头文件的预处理器分支不同
  （`#ifdef __cplusplus`、`restrict`、`_Static_assert` 等），H 的提交说明直接写
  "use same C++ compiler for MHD as for the fuzzer to **get defines right**"。
- `MHD_INTERNAL` 默认展开成 hidden visibility，`mhd_connection_set_*` 这类符号不进静态库的全局符号表。
  所以即使补回声明，链接仍会失败。

H 的改法：

```diff
+# Compile MHD with the SAME compiler used later.
+export CC=$CXX
 ./configure \
+    mhd_cv_cc_attr_visibility_default="no" \
+    mhd_cv_cc_attr_visibility_internal="no" \
+    mhd_cv_cc_attr_visibility_hidden="no" \
```

提交说明里对应两条："export some of the internal symbols to make them available for fuzzing"
与 "use same C++ compiler for MHD as for the fuzzer to get defines right"。

## 判定口径

- **explicit**：harness 在 C++ 下编译期硬失败，不是覆盖率悄悄变小。
- **preexisting**：声明是 `4c39a98`（12-09）撤走的，早于 M（12-29）；M 只是 H 之前
  daemon/connection 子系统最后一次库侧变更，缺陷在 M^1 上同样成立。所以 `introduced_by_this_change=false`。
- **mix**：只修 api（补声明或删调用）仍然链接不过，必须同时改构建配置；两条都在同一个 H 里。

## 探针

`verification/probe.cc` 把 harness 那两处调用抽成 14 行，分别对两版头文件做 `-fsyntax-only`：

| 头文件 | rc | 结果 |
| --- | --- | --- |
| M^1（`a0d3319`）的 `mhd_send.h` | 1 | `use of undeclared identifier 'mhd_connection_set_nodelay_state'` / `'mhd_connection_set_cork_state'` |
| `4c39a98^` 的 `mhd_send.h`（声明仍在） | 0 | 通过 |

复现：`wsl -d Ubuntu -e bash verification/probe.log` 同目录的 `run.sh`。
MHD 的头文件是 C 头，C++ 下需要 `-Drestrict=__restrict__` 与 `-DHAVE_CONFIG_H`，
include 路径要用 `src/incl_priv`（`mhd_sys_options.h`、`mhd_config.h` 都是 configure 生成的）。

## 未做

- 没在 OSS-Fuzz 容器里整包构建（要 gnutls/libgcrypt，还要跑两轮 configure + make）。
  第二条阻塞（visibility / CC≠CXX）按 H 的提交说明与 build.sh diff 判定，没做链接期实测。
- H 的父提交没取到（GitHub API 当天持续 502），H^1 的 harness 是用 `git apply -R` 从 H 版反推的，
  `verification/harness_fix.diff` 里可以看到反向应用前的原始状态。
