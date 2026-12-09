# REAL-40（原 WZ-25） hwloc · mix (`api` + `configuration`) · explicit · introduced

## 1. 上游变更 `M` 是什么

- **仓库**：`https://github.com/open-mpi/hwloc`
- **提交**：`927fe558960207a8e5fae47ea556497c914e4e8f`（`2023-05-24`，`netloc: remove`，父提交 `a6763631dca5973eb5ea5fc8b17ad4127cb48dcf`，于 `2023-06-08` 经 PR #590 合入 `master`）
- **内容**：单笔提交修改 68 个文件（`+15 / -10769`），彻底移除实验性的 `netloc` 子项目：
  1. **头文件与 API 层**：删除 `include/private/netloc.h`、`include/netloc.h`、`include/netloc/*.h` 以及 `netloc/*.c`（含 `netloc_topology_t`、`netloc_topology_construct()`、`netloc_topology_destruct()`）。
  2. **构建产物层**：从顶层 `Makefile.am` 删除 `SUBDIRS += netloc`，并从 `configure.ac` 删除 `NETLOC_SETUP_CORE` 与 `NETLOC_DO_AM_CONDITIONALS`，使构建树不再生成 `./netloc/.libs/libnetloc.a`。

## 2. OSS-Fuzz 修复 `H` 改了什么

- **仓库**：`https://github.com/google/oss-fuzz`
- **提交**：`47a824ff18e4a8b0da2839e8eab189efccf7be2f`（`2025-08-12`，`hwloc: fix build (#13809)`，父提交 `891b98fb4fd95de93805e02f03f0307dc39341b3`）
- **改动**：
  1. `projects/hwloc/hwloc_fuzzer.c`：删掉 `#include "private/netloc.h"` 以及第 36-50 行调用 `netloc_topology_construct` / `netloc_topology_destruct` 的段落，保留 `hwloc_encode_to_base64` / `hwloc_decode_from_base64` 逻辑。
  2. `projects/hwloc/build.sh`：从 `$CXX` 链接参数 `-Wl,--start-group ... -Wl,--end-group` 中删去 `./netloc/.libs/libnetloc.a`。
  3. *顺带无副作用改动核查*：`H` 同时在 `Dockerfile` 加了 `--recurse-submodules`、在 `build.sh` 加了 `-I$SRC/hwloc/private`。经在 `hwloc` 仓库全历史核查，该仓库从未有过 `.gitmodules`，也从未存在 `hwloc/private` 目录（`private/private.h` 始终位于 `include/private/private.h`，由原有的 `-I$SRC/hwloc/include` 命中），因此这两处属于顺手添加的空操作，不涉及其他库侧提交。

## 3. 为什么属于 `explicit / introduced / mix`

- **`introduced = true`**：`projects/hwloc` 于 `2023-05-10`（`3a7fc24ec1c9eccc150373382ab55fd6fc4fcf5b`，PR #10281）接入 OSS-Fuzz，自接入起至 `H^1` 逐字节未变。在 `M^1`（`2023-05-03`）上，`private/netloc.h`、`netloc_topology_*` 与 `./netloc/.libs/libnetloc.a` 全部存在且可正常编译链接；两处断裂均由 `2023-05-24` 的单笔提交 `M` 引入。
- **`explicit`**：先触发编译期 `fatal error`，修完源码后又触发链接期找不到静态库硬失败。
- **`mix`（`["api", "configuration"]`）**：按数据集五类优先级与 `mix` 规则，单一类别无法覆盖修复需求——若只修 `api`（改 `hwloc_fuzzer.c`），`.o` 能编过，但 `build.sh` 硬编码的 `./netloc/.libs/libnetloc.a` 仍导致链接失败；若只修 `configuration`（改 `build.sh`），`hwloc_fuzzer.c` 本身无法编译。两项阻塞同源于单笔 `M`，且由单笔 `H` 一并清除。

## 4. 验证证据（四象限探针）

见 `verification/probe.log` 与复现脚本 `verification/run_probe.py`：

| 组合 | 编译 `hwloc_fuzzer.o` | 链接 `hwloc_fuzzer` | 运行 `LLVMFuzzerTestOneInput` |
| --- | --- | --- | --- |
| `[A]` `h(H^1) × lib(M^1)` | `rc=0` | `rc=0`（含 `libnetloc.a`） | `rc=0` |
| `[B1]` `h(H^1) × lib(M)` | `rc=1`（缺 `private/netloc.h` 及 `netloc_topology_*`） | - | - |
| `[B2]` `h(仅修 API) × lib(M)` | `rc=0` | `rc=1`（缺 `./netloc/.libs/libnetloc.a`） | - |
| `[C]` `h(H) × lib(M)` | `rc=0` | `rc=0` | `rc=0` |

## 5. 未做事项（`budget_note`）

本机使用 MinGW-w64 `gcc` + `ar` 基于 `M^1` / `M` 真实头文件树、`hwloc/base64.c` 与静态库产物路径完成了四象限编译、链接与运行对照；未在 Linux Docker 容器内运行完整的 `./autogen.sh && ./configure && make` 流程。
