# REAL-32（原 WZ-10） gpsd · api · explicit · introduced

lexer_init 增加 gpsd_errout_t* 参数，旧 harness 一参调用编译失败（too few arguments）。

证据级别：B（上游 diff + 调用点）。
