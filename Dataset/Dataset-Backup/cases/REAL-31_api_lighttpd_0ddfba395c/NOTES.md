# REAL-31（原 WZ-09） · lighttpd · silent / preexisting / api

## 一句话

`lighttpd` 的 `buffer.h` 将 `buffer_is_valid_UTF8()` 声明为 `__attribute_pure__`，而 OSS-Fuzz 里的 `fuzz_utils.c` 在 `case 2` 中只调用、不消费返回值：`buffer_is_valid_UTF8(b);`。编译器在 `-O1` 及以上判定该调用无副作用、结果未使用并整条删除，目标函数一次都不执行；编译通过、运行不崩，覆盖率却恒为 0。

## 事实链

| 项 | 值 |
| --- | --- |
| M | `7c7fd6819eded98a2c20b4b6e17e73d4c278d1a1`（2026-07-14，`[h2] fix custom error handler w/ req body (fixes #3316)`，`src/h2.c`） |
| H | `0ddfba395c634ac915c7a1315e8c4d6f2bd03d8c`（2026-09-18，`lighttpd: consume the buffer_is_valid_UTF8() result so the call survives -O1 (#16122)`） |
| patch_id | `554d0c0e84afd4416ac447da0b23f99bbb1da4cc` |

## 退化机制

1. **库侧长期属性声明**：`src/buffer.h:193-195` 将校验接口标为纯函数：
   ```c
   __attribute_nonnull__()
   __attribute_pure__
   int buffer_is_valid_UTF8(const buffer *b);
   ```
   该声明在 lighttpd 仓库中长期存在（可追溯至 2019 年 `[core] __attribute_pure__` 提交系列）。
2. **Harness 侧丢弃返回值**：`projects/lighttpd/fuzz_utils.c` 的 `case 2` 仅写 `buffer_is_valid_UTF8(b);`，未接收返回值。
3. **优化期静默删除调用**：在 `-O1`/`-O2` 优化下，编译器认为 `pure` 函数无副作用且返回值被丢弃，直接优化消除整个调用，导致 `case 2` 分支下的 UTF-8 校验逻辑彻底失活。

## M/H 时序与分类判据

- **preexisting (`introduced_by_this_change = false`)**：`buffer.h` 的 `__attribute_pure__` 声明与 `fuzz_utils.c` 丢弃返回值的问题均早于 `M` 长期存在，`h(M^1)` 与 `h(M)` 行为完全一致。
- **silent (`need_visibility = silent`)**：构建、链接、fuzz 运行全部正常且零告警/零崩溃，但目标函数在优化后从机器码层面被直接消除，属于典型的“静默零覆盖”退化。
- **H 修复 (`#16122`)**：在 `projects/lighttpd/fuzz_utils.c` 中引入 `static volatile int utf8_sink;`，将 `case 2` 改为 `utf8_sink = buffer_is_valid_UTF8(b);`，使调用产生可观察副作用从而保留调用指令。

## Rationale

- **中文**：lighttpd 的 buffer.h 给 buffer_is_valid_UTF8 标了 __attribute_pure__：该函数的返回值只依赖参数与全局内存，且无副作用。harness 的 case 2 写成 `buffer_is_valid_UTF8(b);`——只调用、丢掉返回值。编译器据此认定这次调用没有任何可观察效果，在 -O1 就把整条调用删掉，case 2 的函数体退化成一条 ret。于是 fuzz_utils 虽然构建成功、也能跑，但 UTF-8 校验这条路径的覆盖率恒为 0，属于典型的隐性（silent）退化：不报错、不崩溃，只是目标代码永远执行不到。修复不需要动库，只要把返回值写到一个 volatile 变量里，让调用有可观察效果。
- **English**：buffer.h declares buffer_is_valid_UTF8 with __attribute_pure__. The harness calls it in case 2 and discards the result, so the compiler sees no observable effect and deletes the call; at -O1 the case body is a bare `ret`. The target still builds and runs, but the UTF-8 validation path has zero coverage - a silent gap. The fix is harness-side only: store the result in a volatile sink. (H=0ddfba395c63, #16122.)

## 证据链与边界说明

- `input/harness/oss-fuzz/fuzz_utils.c` — H^1 版本 harness（`case 2` 丢弃 `buffer_is_valid_UTF8(b)` 返回值）。
- `verification/harness_fix.diff` — 上游 OSS-Fuzz 修复提交 `0ddfba395c63`（`+4/-1`）。
- `verification/probe.log` — 本地 clang 21.1.8 `-O1`/`-O2` 同构反汇编探针：`discarded_form` 函数体仅生成 `retq`，而 `used_form`（写入 `volatile` sink）保留 `callq buffer_is_valid_UTF8@PLT`。
- **evidence_level = B（budget / 局限）**：未在 OSS-Fuzz 容器中整包重编 `lighttpd`，通过源码逐行比对、上游 PR `#16122` 提交说明与本地 `-O1/-O2` 编译器探针形成完整闭环证据。
