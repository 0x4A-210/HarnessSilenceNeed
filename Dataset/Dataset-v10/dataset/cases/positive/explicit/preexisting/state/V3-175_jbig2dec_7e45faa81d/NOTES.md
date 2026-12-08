# V3-175 — jbig2dec @ 7e45faa81dea

- label: **positive** / explicit / type `state` / introduced_by_this_change = False
- M: `7e45faa81deadc4a3b4419a9e76a17782e8034f4`  (Update jbig2dec stuff for 0.18 release.)
- M^1: `0c5c418eec4f0877c8b9a36f57504accf6457c19`
- H: `8faac99098ad28db35d12376e602294772c006c7` (OSS-Fuzz harness fix)
- H^1: `8cfcd03fd575cfb4790caba119c468eb4666eca8` (old harness revision)
- source: `input/source/` = 61 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/jbig2dec/jbig2_fuzzer.cc`, `projects/jbig2dec/build.sh` (target `jbig2_fuzzer`)

## 理由
OSS-Fuzz 旧 jbig2_fuzzer.cc 自带一个按对齐前缀记录 size 的自定义分配器，但 realloc 路径在分配后才用旧 size 做上限判断，且 alloc/free 的边界检查不完整，跨多次分配会破坏记账并导致越界访问/崩溃。H（8faac9909，2020-02-20，'Fixes for bugs in the custom allocator'）重写 alloc/free/realloc 的记账、对齐和上限检查。该缺陷是 harness 分配器状态维护错误，与库版本 M 无关，M^1 上同样存在，故 introduced=false。属于显式 state 退化。

## Rationale
The old OSS-Fuzz jbig2_fuzzer.cc stores the allocation size in an aligned prefix but its realloc path checks the old size only after allocating and its alloc/free bounds checks are incomplete; across allocations the bookkeeping is corrupted, leading to out-of-bounds access/crash. H (8faac9909, 2020-02-20, 'Fixes for bugs in the custom allocator') rewrites the alloc/free/realloc accounting, alignment and limit checks. This is harness allocator state maintenance, independent of the library M and present at M^1, hence introduced=false. Explicit state degradation.

## 证据
- H^1 custom allocator keeps a global `total`, stores size before the returned pointer, and adjusts it in alloc/free/realloc
- H 8faac9909 adds `if (size > MAX_ALLOCATION - total + oldsize) return NULL;` in realloc and rewrites the alloc/free bounds checks
- H diff is harness-only; the broken allocator exists at M^1

