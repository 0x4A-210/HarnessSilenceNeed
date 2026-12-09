# REAL-35（原 WZ-16） · libmicrohttpd2 · explicit / introduced / state

## 一句话

MHD 把「连接能闲多久、最后一次活动在什么时候」这两个状态从 `MHD_Connection` 上搬进专用结构体
`mhd_ConnTimeoutData`，还顺手挂上了按超时排序的链表节点；harness 仍在给旧字段赋值 → C++ 编译失败。

## 事实链

| 项 | 值 |
| --- | --- |
| M | `dbda6df50c6f3338854ddb70318b29b9705407ee`（2025-12-24，"Moved connection timeout data to dedicated struct"） |
| M^1 | `9f8d5675a8d2c3f386f806c6ecc7fffcf40ecdbf` |
| H | `c89b44e2d2eeda2c94051af7ce9f3d4deb19e32e`（#14842，2026-01-26） |
| patch_id | `64db44ee10b1f5d9a953b62c1bb82ab2f4f17b86` |

M 在 `src/mhd2/mhd_connection.h` 里新增：

```c
struct mhd_ConnTimeoutData
{
  uint_fast32_t milsec;                       /* 最大空闲时长，0 表示不超时 */
  uint_fast64_t last_act;                     /* 最后一次网络活动的时刻 */
  mhd_DLNKDL_LINKS (MHD_Connection, tmout_list);  /* 按超时排序的链表节点 */
};
```

并把 `MHD_Connection` 里的 `connection_timeout_ms` / `last_activity` 换成 `timeout`。
`conn_timeout.c`（36 行）、`daemon_add_conn.c`、`upgrade_proc.c`、`conn_get_info.c`、`events_process.c`
所有读写点一并改成 `c->timeout.milsec` / `c->timeout.last_act`。

这一串重构的相邻提交（都在 M 前后两周内）：

- `72e0245`（12-22）超时单位从**秒**改成**毫秒**
- `11a54be`（12-23）`mhd_stream_is_timeout_expired` → `mhd_conn_is_timeout_expired`
- **`dbda6df`（12-24）超时数据搬进专用结构体** ← M
- `808dd87`（12-26）自动关闭所有过期连接

## H^1 的 harness 在做什么

```cpp
// connection_helper.cpp:178-179
c.connection_timeout_ms = fdp.ConsumeIntegralInRange<uint32_t>(0, 4096);
c.last_activity = 0;
```

```cpp
// fuzz_connection.cpp:133
mhd_stream_is_timeout_expired(&connection);
```

也就是 harness 在**手工给一个连接对象造超时状态**：闲多久、上次活动什么时候。

## 探针

`verification/probe.cc` 只有 8 行，把上面那两行赋值抽出来，对两版 `mhd_connection.h` 做 `-fsyntax-only`：

| 头文件 | rc | 结果 |
| --- | --- | --- |
| M^1（`9f8d567`） | 0 | 通过 |
| M（`dbda6df`） | 1 | `no member named 'connection_timeout_ms'` / `'last_activity'` |

[B] 里还有一条 `MHD_SUPPORT_HTTP2 is defined, but mhd_MULTI_HTTP_VER_BUILD is not`，
是 M 树没重新 configure、复用了另一棵树的 `src/incl_priv` 造成的，与本条无关，日志里已注明。

## 为什么是 state 而不是 api

单纯改签名/改名字那类归 api。这次改的是**状态的存储形态**：

1. 两个标量变成一个子结构；
2. 除两个量之外还多了一个链表挂接点（说明超时状态开始被当作可排序、可遍历的对象管理）；
3. 同一串提交把单位从秒换成毫秒（`72e0245`）——同一个数值在新旧代码里含义不同；
4. 最后 `808dd87` 让 daemon 自动关闭所有过期连接，超时从「被查询」变成「主动驱动」。

harness 依赖的是旧的那套建模，M 之后它不复存在。

## 归属

`introduced_by_this_change = true`：M^1 上能编译（[A] rc=0），M 上不能（[B] rc=1），
H 的修复也只是三处 1:1 改名，没有语义改动。

## 需要说明的一处取证妥协

H^1 的 `connection_helper.cpp` 拿不到原始文件（jsDelivr 对该路径持续返回 403），
用的是 WZ-15 的 H^1（`bdaf4b657f` 的父版本）——该文件在这两次之间没有改动，
第 178-179 行同样是 `c.connection_timeout_ms` / `c.last_activity`，与 H 补丁的上下文行一致。
`fuzz_connection.cpp` 则是从 H 版反向 `git apply -R` 得到的，可信。
