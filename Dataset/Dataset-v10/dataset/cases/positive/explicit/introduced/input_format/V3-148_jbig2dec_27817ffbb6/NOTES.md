# V3-148 — jbig2dec @ 27817ffbb6aa

- label: **positive** / explicit / type `input_format` / introduced_by_this_change = True
- M: `27817ffbb6aa4ba9d3ef4601538c1f83a74de5b9`  (Bug 709786: Update Memento to latest.)
- M^1: `dc15c39bbbddc90f79c14563d2eb5a794106be8f`
- H: `91677ca45b71fefe4719fcb9fe1088a4cf626ed3` (OSS-Fuzz harness fix)
- H^1: `af021869e2044b6ef8e586f575aefc0a48862c61` (old harness revision)
- source: `input/source/` = 60 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/jbig2dec/jbig2_fuzzer.cc`, `projects/jbig2dec/build.sh` (target `jbig2_fuzzer`)

## 理由
jbig2dec M（Update Memento to latest）重写了库内的 Memento 分配跟踪（2725 行）。新记账方式下，构造的 JBIG2 输入更早触到 OSS-Fuzz harness 自定义分配器的 1 GiB 上限，jbig2_ctx_new() 返回 NULL；H^1 的 jbig2_fuzzer.cc 没有判空，直接把它交给 jbig2_data_in() 导致空指针解引用。H（91677ca45，2026-10-28）补 `if (ctx == NULL) return 0;` 并把 sum 改为 size_t。M^1 使用旧 Memento 版本，相同输入不会触顶，故 introduced=true。属于显式 input_format 退化（输入驱动的分配失败）。

## Rationale
jbig2dec M ('Update Memento to latest') rewrites the in-library Memento allocation tracker (2725 lines). Under the new accounting, a crafted JBIG2 input reaches the OSS-Fuzz harness's 1 GiB custom-allocator cap earlier; jbig2_ctx_new() returns NULL and the H^1 jbig2_fuzzer.cc, which does not check it, passes it to jbig2_data_in(), dereferencing NULL. H (91677ca45, 2026-10-28) adds `if (ctx == NULL) return 0;` and changes the page-byte sum to size_t. M^1 uses the previous Memento version and does not reach the cap for the same input, hence introduced=true. Explicit input_format degradation (input-driven allocation failure).

## 证据
- M 27817ffb replaces memento.c wholesale (2725 lines changed), changing allocation accounting used by jbig2dec
- H^1 jbig2_fuzzer.cc: `ctx = jbig2_ctx_new(&allocator,...); if (jbig2_data_in(ctx, data, size) == 0)` with no NULL check
- H 91677ca45 adds `if (ctx == NULL) return 0;` and `size_t sum`
- M^1 dc15c39b uses the previous Memento implementation

