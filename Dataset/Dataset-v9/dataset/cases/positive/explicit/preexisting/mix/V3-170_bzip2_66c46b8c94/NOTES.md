# V3-170 — bzip2 @ 66c46b8c9436

- label: **positive** / explicit / type `mix` / introduced_by_this_change = False
- M: `66c46b8c9436613fd81bc5d03f63a61933a4dcc3`  (CI: change how pytest is installed for latest debian)
- M^1: `215b326c25dc419e03e859b1534dc5b4e8ded3d2`
- H: `745471a8a36fb54f1306e6157e105a3628e40318` (OSS-Fuzz harness fix)
- H^1: `d94076d68f841419e155dad6c43e399b2824dbf3` (old harness revision)
- source: `input/source/` = 76 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/bzip2/bzip2_fd.c`, `projects/bzip2/build.sh` (target `bzip2_fd`)

## 理由
OSS-Fuzz 旧 bzip2_fd.c 把高层 BZ2_bzWriteOpen/BZ2_bzWriteClose64 与宏 BZ2_bzwrite 混用（后者并非低层 BZ2_bzWrite），参数类型 size_t/int 混用，且不检查 BZ_OK、不判 bzf2/mkstemp/fopen 失败，错误路径还会 abort。H（745471a8a，2026-03-07，'correct API mixing and wrong parameter types'）改用 BZ2_bzWrite、统一 unsigned int、检查每个返回码并补齐失败路径的资源清理。两个维度都必须修，且缺陷是 harness 自身的，与库 M 无关，M^1 上同样存在，故 introduced=false。属于显式 mix（api + lifecycle）。

## Rationale
The old OSS-Fuzz bzip2_fd.c mixes the high-level BZ2_bzWriteOpen/BZ2_bzWriteClose64 with the macro BZ2_bzwrite (not the low-level BZ2_bzWrite), mixes size_t with int/size parameters, ignores BZ_OK, and does not check bzf2/mkstemp/fopen failures (aborting on some). H (745471a8a, 2026-03-07, 'correct API mixing and wrong parameter types') switches to BZ2_bzWrite, unifies unsigned int, checks every return and cleans up all failure paths. Both dimensions are required; the defect is harness-side and present at M^1, hence introduced=false. Explicit mix (api + lifecycle).

## 证据
- H^1: `BZ2_bzwrite(bzf, (void*)data, size);` while opened with BZ2_bzWriteOpen and closed with BZ2_bzWriteClose64
- H^1 does not check bzerr after BZ2_bzWriteOpen and uses bzf2 without a NULL check
- H 745471a8a replaces it with `BZ2_bzWrite(&bzerr, bzf, ...)`, adds `if (bzerr != BZ_OK) return;`, `if (!bzf2) return;`, and aborts-free failure handling

