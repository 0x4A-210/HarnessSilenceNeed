# REAL-27（原 WZ-03） apache-httpd · lifecycle · explicit · preexisting

fuzz_parse 每轮 `apr_pool_create(&v, NULL)` 建一个子池解析请求行，但从不解散：解析成功也不 apr_pool_destroy(v)，只有异常/失败分支才 terminate。libFuzzer 在同一进程里跑成千上万轮，池与其中的分配逐轮堆积，LSan 在退出时判定 direct leak 并 abort。H 补上 `apr_pool_destroy(v)` 与创建失败处理。

证据级别：B（上游 fix diff + 代码级推理，未在本地重跑 LSan/ASan）。
