# REAL-49（原 WZ-34） libcoap · lifecycle · explicit · introduced

libcoap 提交 `M=ba09d0f643`（2025-01-27，“coap_delete_pdu: Add in multi-threaded lock protection”）在 `coap_delete_pdu()` 入口加入了 `coap_lock_lock(NULL, return);`。当启用线程安全（当时 OSS-Fuzz 默认启用）时，`coap_lock_lock_func()` 首行检查 `if (!coap_started) return 0;`。未调用 `coap_startup()` 的三个 OSS-Fuzz 入口（`pdu_parse_{udp,tcp,ws}_target.c`）中，`coap_pdu_init()` 仍照常分配 `coap_pdu_t` 与缓冲，但 `coap_delete_pdu()` 直接提前返回跳过 `coap_delete_pdu_lkd()`，造成 LSan 显式泄漏报错。一天后上游在 `H=895b0dfd9f` 补入 `coap_startup()` / `coap_cleanup()`。

## 三象限验证结果（见 `verification/probe.log`）

- `h(M^1) x lib(M^1)`（WSL real `libcoap-3.a` + ASan/LSan）：`exit_code=0`，0 泄漏；MinGW 计数 `allocs=20 frees=20 leaked=0`。
- `h(M^1) x lib(M)`（WSL real `libcoap-3.a` + ASan/LSan）：`ERROR: LeakSanitizer: detected memory leaks`（1422 字节 / 18 allocations，栈顶在 `coap_pdu.c:119,144`），`exit_code=1`；MinGW 计数 `allocs=20 frees=0 leaked=20`。
- `h(H) x lib(M)`（补 `coap_startup()`/`coap_cleanup()`，MinGW 计数）：`allocs=20 frees=20 leaked=0`。

证据级别：**B**（WSL real `libcoap-3.a` M^1/M LSan 实测 + MinGW 三象限探针 + 上游 H diff）。
