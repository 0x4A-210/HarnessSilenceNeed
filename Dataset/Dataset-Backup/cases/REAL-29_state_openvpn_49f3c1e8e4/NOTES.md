# REAL-29（原 WZ-06） openvpn · state · explicit · preexisting

H (#15094) 同时修复了两处 harness 侧状态初始化缺陷：
1. `fuzz_verify_cert.c` 的 `init_session()` / `init_session_opt()` 显式用 `memset(..., 0xFE, ...)` 填充结构体，导致未手动置空的指针字段保留 `0xFEFEFEFEFEFEFEFE` 脏值，在合法证书输入上立即触发 ASan stack-overflow，且 `ALLOC_OBJ_GC` 后误查未初始化局部变量 `opt == NULL`。
2. `fuzz_packet_id.c` 将 `memcpy` 错写成 `memcmp`，跨轮序列化状态从未恢复，且将 `struct timeval *` 错传给 `localtime()`。

证据级别：B（上游 fix diff + 代码级推理）。
