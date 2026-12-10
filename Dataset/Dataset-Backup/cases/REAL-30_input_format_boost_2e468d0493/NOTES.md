# REAL-30（原 WZ-07） boost · input_format · silent · preexisting

harness 用 `ConsumeRandomLengthString(5)` / `(3)` 取路径片段：每个 path 组件最多 5 字节、扩展名最多 3 字节。boost::filesystem::path 的多级分隔符、长文件名、扩展名迭代、词法边界等分支基本不可达。H 去掉三个上限后 edge coverage 由 584 涨到 712（+21.92%）。

证据级别：B（上游 fix diff + 代码级推理）。
