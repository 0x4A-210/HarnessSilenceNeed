# V3-137 — njs @ ef08c9585090

- label: **positive** / explicit / type `mix` / introduced_by_this_change = True
- M: `ef08c9585090b1c41df45a9101a1ba850b6e55ef`  (Refactored file hierarchy.)
- M^1: `7ea2b7f5b91243960a511ee1f3da48644ea59b3d`
- H: `c58e524b8d4366c82eb72981761931018855c949` (OSS-Fuzz harness fix)
- H^1: `0073eebe041629978a8c1591e90b729076c02d4d` (old harness revision)
- source: `input/source/` = 168 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/njs/njs_process_script_fuzzer.c`, `projects/njs/build.sh` (target `njs_process_script_fuzzer`)

## 理由
njs M（Refactored file hierarchy）把 njs/ 和 nxt/ 下的头文件与源文件整体移动到 src/，并在同一重构中把 nxt_* 类型改名为 njs_*。OSS-Fuzz 旧 build.sh 仍用 `-Inxt -Ibuild -Injs` 并链接 `build/libnxt.a`，头文件和库都找不到；即使修好路径，旧 harness 里的 nxt_array_t/nxt_lvlhsh_t/nxt_queue_t 等类型也已改名。H（c58e524b8，2019-08-01）把 -Injs 改为 -Isrc、去掉 libnxt，并把字段类型改成 njs_*。两个维度都必须修，M^1 上旧路径/旧类型仍可用，故 introduced=true。属于显式 mix（api + configuration）。

## Rationale
njs M ('Refactored file hierarchy') moves headers/sources from njs/ and nxt/ into src/ and renames nxt_* types to njs_*. The old OSS-Fuzz build.sh still uses `-Inxt -Ibuild -Injs` and links `build/libnxt.a`, so headers and archive are missing; even with fixed paths, the harness still uses nxt_array_t/nxt_lvlhsh_t/nxt_queue_t. H (c58e524b8, 2019-08-01) changes -Injs to -Isrc, drops libnxt, and rewrites the types to njs_*. Both dimensions are required; M^1 still has the old paths/types, hence introduced=true. Explicit mix (api + configuration).

## 证据
- M ef08c958 moves njs/* and nxt/* to src/* (git shows R082/R100 renames) and renames nxt_* to njs_*
- H^1 build.sh: `-Inxt -Ibuild -Injs` and links `build/libnxt.a build/libnjs.a`
- H^1 harness fields: nxt_array_t, nxt_lvlhsh_t, nxt_queue_t; includes nxt/nxt_*
- H c58e524b8 changes to `-Inxt -Ibuild -Isrc`, links only build/libnjs.a, and rewrites the fields to njs_array_t/njs_lvlhsh_t/njs_queue_t

