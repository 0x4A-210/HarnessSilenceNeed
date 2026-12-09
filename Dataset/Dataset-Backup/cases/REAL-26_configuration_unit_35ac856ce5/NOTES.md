# REAL-26（原 WZ-01） unit · configuration · explicit · introduced

M 把构建产物镜像进 build/lib 与 build/include，harness 的 -I/-L 全部指旧位置。

证据级别：B（上游 diff + 链接探针，未整包构建 unit）。
