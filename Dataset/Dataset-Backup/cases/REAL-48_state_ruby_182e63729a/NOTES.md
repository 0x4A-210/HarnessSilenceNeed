# REAL-48（原 WZ-33） ruby · state · silent · preexisting

`projects/ruby/fuzz_ruby_gems.c` 在 `if (!ruby_initialized)` 一次性静态初始化块中消费 `bs` 的前 4 字节（为 UBSan workaround 提供动态种子），但之后未调用 `ByteStream_init(&bs, data, size);` 重置读指针。

- **为什么是 silent**：运行全过程不崩、不报编译错、不泄漏，总是返回 `0`。
- **为什么是 state**：`static bool ruby_initialized` 使第 1 轮与第 2 轮处在不同的前置状态，同一输入在首轮从字节 `+4` 解析（`<8` 字节输入甚至直接静音早退），在后续轮次从 `+0` 解析，导致复现崩溃依赖之前跑过哪些输入。
- **探针实测**（`verification/probe.c` / `verification/probe.log`）：`H^1` 上 `tc12` 给出 `o1=2, remaining=4` vs `o2=1, remaining=8`，`tc6` 首轮静默早退；`H` 补上 `ByteStream_init` 后两轮完全一致（`f1=1 == f2=1`、`fs1=7 == fs2=7`）。

证据级别：**B**（独立还原的 harness 状态机 C 探针实测 + 上游 H diff）。
