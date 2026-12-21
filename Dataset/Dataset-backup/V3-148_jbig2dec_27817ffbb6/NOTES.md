# V3-148 — jbig2dec @ 27817ffbb6aa

- label: **negative** / explicit / type `input_format` / introduced_by_this_change = null
- M: `27817ffbb6aa`  (Bug 709786: Update Memento to latest.)
- M^1: `dc15c39bbbddc90f79c14563d2eb5a794106be8f`
- source: `input/source/`；`change.diff` = `git diff --full-index M^1 M`
- harness: projects/jbig2dec/jbig2_fuzzer.cc, projects/jbig2dec/build.sh (target jbig2_fuzzer)

## 理由
M（27817ffb，“Bug 709786: Update Memento to latest”）仅更新随库附带的 Memento 调试分配器（memento.c/memento.h）。但该 OSS-Fuzz 构建并未开启 MEMENTO（build.sh 无 -DMEMENTO、源码无 --enable-memento），memento.h 在未定义 MEMENTO 时把 Memento_* 宏展开为空，因此 Memento 根本没有被编入 fuzzer，本次更新对 jbig2_fuzzer 二进制没有任何影响。harness 里 jbig2_ctx_new() 在 jbig2_data_in() 喂入数据之前调用，仅分配固定大小的上下文（此时自定义分配器 used=0、上限为 32 MiB），与输入无关，任何输入都无法把它逼到上限返回 NULL——原标注所述“输入驱动分配器触顶→jbig2_ctx_new 返回 NULL→空指针解引用”在该构建下不可达。重新编译 h(M^1)×lib(M) 并运行，无编译错误、无崩溃。本次改动对 harness 行为没有可观测影响，harness 仍然充分，属阴性。原 H（91677ca4，补 NULL 判空）是通用健壮性修复，并非由本次 M 引入，故 introduced 置空。

## Rationale
M (27817ffb, 'Bug 709786: Update Memento to latest') only updates the bundled Memento debug allocator (memento.c/memento.h). The OSS-Fuzz build does not enable MEMENTO (build.sh has no -DMEMENTO, the sources have no --enable-memento), and memento.h expands the Memento_* macros to nothing when MEMENTO is undefined, so Memento is not compiled into the fuzzer at all and this update has no effect on the jbig2_fuzzer binary. In the harness, jbig2_ctx_new() is called before jbig2_data_in() feeds any input and allocates only a fixed-size context (the custom allocator has used=0 and a 32 MiB cap at that point), independent of the input, so no input can drive it to the cap and return NULL -- the original 'input-driven allocator limit -> jbig2_ctx_new returns NULL -> NULL deref' mechanism is unreachable in this build. Rebuilding h(M^1) x lib(M) and running it produced no compile error and no crash. The change has no observable effect on harness behaviour; the harness stays adequate: a negative. The original H (91677ca4, adds a NULL guard) is a general robustness fix, not introduced by this M, so introduced is cleared.

## 重新判定 (2026-12-21)
原标注为 positive / explicit / introduced。经复核（人工读码 + 实际重编译 h(M^1)×lib(M) 并运行，无编译错误、无崩溃）改判为 **negative**：本次 M 对该 fuzzer 二进制没有可观测影响。原 H（`91677ca45b71fefe4719fcb9fe1088a4cf626ed3`）为与本次 M 无因果关系的 harness/健壮性修复，故已把 label 置为 negative、introduced/gap 置空、meta.H 置空。本样本已移入 Dataset-backup。
