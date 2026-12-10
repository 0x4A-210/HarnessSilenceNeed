# REAL-33（原 WZ-12） tinyusb · configuration · explicit · preexisting

项目自带 make.mk 用 ?= 把 -fsanitize=fuzzer / -fsanitize=address 写进 CFLAGS，与 OSS-Fuzz 选择的 sanitizer 与引擎冲突；net_ncm 还绕过 $LIB_FUZZING_ENGINE。

证据级别：B（make.mk 源码 + H 提交说明 + 本地 clang 冲突探针）。
