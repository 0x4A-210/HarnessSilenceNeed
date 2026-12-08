# SN-05 — njs @ d594d5f8410f

- label: **positive** / explicit / type `configuration` / introduced_by_this_change = False
- M: `d594d5f8410fb912eadcb155cfb54aba088aa8bf`  (Reimplemented "bound" functions according to specification.)
- M^1: `9be0789e9a503d8c6554b547b72594b9d8215f28`
- H: `6f7dfda6098549eb46d93e36c536dfc1fb651e47` (OSS-Fuzz harness fix)
- H^1: `6ea69ad37d87eabfacf7c24e0f106297eae06080` (old harness revision)
- source: `input/source/` = 170 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/njs/njs_process_script_fuzzer.c`, `projects/njs/build.sh` (target `njs_process_script_fuzzer`)

## 理由
库在 nxt_*→njs_* 重构中移除了 njs_builtin.h 及 njs_constructor_init/njs_object_init 等内部符号；OSS-Fuzz 旧 njs_process_script_fuzzer.c 仍包含该头并实现 console.help，直接编译失败。H（6f7dfda60，2019-11-15，标题 'Fix broken build'）删除该 include 和 help 实现。按本样本的 M（2019-11-14，一处无关的 bound 函数实现），旧 harness 在 M 和 M^1 都已无法编译，故 introduced=false。属于显式 configuration（头文件/构建期符号集合）退化，也可视为内部 api 移除导致的构建失败。

## Rationale
The nxt_*→njs_* refactor removed njs_builtin.h and internal symbols njs_constructor_init/njs_object_init; the old OSS-Fuzz njs_process_script_fuzzer.c still includes the header and implements console.help, so it no longer compiles. H (6f7dfda60, 2019-11-15, 'Fix broken build') drops the include and the help implementation. With the chosen unrelated M (2019-11-14), the old harness fails both at M and M^1, hence introduced=false. Explicit configuration degradation (header/build-time symbol set), caused by an internal api removal.

## 证据
- H^1 harness line 21: `#include <njs_builtin.h>`; the header is absent from the njs tree at M
- H^1 uses njs_constructor_init/njs_object_init in njs_ext_console_help
- H 6f7dfda60 removes the include and the entire help implementation
- H diff is harness-only; the same compile failure exists at M^1

