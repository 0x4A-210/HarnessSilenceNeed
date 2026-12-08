# V3-162 — libpng @ 838b2e89ad58

- label: **positive** / explicit / type `mix` ['lifecycle', 'api'] / introduced_by_this_change = False
- change: https://github.com/pnggroup/libpng/commit/838b2e89ad5882597d24ce3c47c8d7461492cc97 (build: Deprecate the POINTER_INDEXING config option)
- origin: real_commit; route: fix_anchored; gt: oss_fuzz_fix
- harness: intree ['contrib/oss-fuzz/libpng_transformations_fuzzer.cc'] (target `libpng_transformations_fuzzer`)
- fix H: https://github.com/pnggroup/libpng/commit/2d899901da2bcafd088df067c891ffab6f2d0087

## 理由
本次提交 M（838b2e89ad，2026-03-06，'build: Deprecate the POINTER_INDEXING config option'）只删除 pngwutil.c 中 POINTER_INDEXING 相关代码并改动 scripts/pnglibconf.dfa（+5/-48），是纯库构建设置改动，不触碰任何 harness。libpng 的 fuzz 入口位于库仓库自身的 contrib/oss-fuzz/（intree harness）；oss-fuzz 的 projects/libpng 在该 oss 修订（c52d3c7d，2026-04-01）下只有 Dockerfile 和 project.yaml，没有 build.sh，Dockerfile 以 `git clone -b master` 拉取 libpng 并把 libpng/contrib/oss-fuzz/build.sh 拷到 $SRC，因此实际被构建、被 fuzz 的是 libpng 的 master 分支。本机 fixture 原先检出的是后来成为默认分支的 libpng18，而该分支不含 contrib/oss-fuzz；为使 strict 主线检查与 oss-fuzz 实际构建分支一致，已把 hd/repos/libpng 检出到 master（M、M^1、H 均在 master first-parent 上）。旧 harness（25ec74f92 于 2026-01-12 添加，f88784b35 lint 后未再改）在 test_png_transformations 中把 `row = malloc(rowbytes)` 放在 setjmp 之后，只在正常路径 free；当 png_read_row() 触发 png_error/longjmp（例如 IDAT CRC 错误）时该缓冲区不会释放，量化分支的 256 项 palette 缓冲区同样如此。ASan 构建回放 M^1 语料（build.sh 把 $SRC/libpng 下所有 *.png 压进 seed corpus，按内容去重后 189 个）时，h(旧)×lib(M^1) 与 h(旧)×lib(M) 各有 3 个输入被 LeakSanitizer 报 direct leak（rc=77，分配栈顶 test_png_transformations libpng_transformations_fuzzer.cc:93:32），h(H)×lib(M) 为 0。第二个独立维度是 API 误用：旧 harness 在 png_read_png 之前调用 png_set_scale_16/png_set_packing/png_set_expand，而 libpng-manual.txt 明确要求使用 png_transforms 且此时不得调用任何 png_set_transform() 函数；H 改为 PNG_TRANSFORM_SCALE_16|PACKING|EXPAND 标志。H（2d899901，2026-03-09，'oss-fuzz: Fix memory leaks and API misuse in the transformations fuzzer'）同时修复泄漏与 API 误用。泄漏自 harness 添加之日起就存在，与 M 无关（M^1 上同样崩溃），故 introduced=false。触发输入取自仓库自带的 contrib/testpngs/crashers/badcrc.png（67 字节，1×1 1-bit 灰度，IDAT CRC 错误），复制为 triggers/V3-162_libpng_badcrc_row_leak.png。补充说明：只修泄漏、保留旧 png_read_png 用法的部分修复 harness 在该语料上回放 0 崩溃，即本样例的显式运行期信号来自 lifecycle 分量；api 分量有上游手册明文依据的契约违规，由同一个维护者提交一并修复，两个分量共同构成 mix。

## Rationale
M (838b2e89ad, 2026-03-06, 'build: Deprecate the POINTER_INDEXING config option') only removes the POINTER_INDEXING code from pngwutil.c and edits scripts/pnglibconf.dfa (+5/-48): a pure library build-configuration commit that touches no harness. libpng's fuzz entry points live in the library repo itself under contrib/oss-fuzz/ (an intree harness). At the pinned oss revision (c52d3c7d, 2026-04-01) oss-fuzz's projects/libpng contains only Dockerfile and project.yaml, no build.sh; the Dockerfile clones libpng with `git clone -b master` and copies libpng/contrib/oss-fuzz/build.sh into $SRC, so the branch actually built and fuzzed is libpng's master branch. The local fixture was checked out on libpng18 (the later default branch, which does not contain contrib/oss-fuzz at all), so hd/repos/libpng was switched to master to make the strict mainline checks match the branch oss-fuzz builds; M, M^1 and H are all on master's first-parent line. The old harness (added by 25ec74f92 on 2026-01-12, unchanged by the lint commit f88784b35) allocates `row = malloc(rowbytes)` after setjmp and frees it only on the normal path; when png_read_row() raises png_error/longjmp (for example on a corrupt IDAT CRC) the buffer is never freed, and the 256-entry palette buffer of the quantization branch has the same defect. Replaying the M^1 corpus (build.sh zips every *.png under $SRC/libpng into the seed corpus; 189 distinct files after content dedup) on the ASan build yields 3 LeakSanitizer direct-leak crashes at both h(old) x lib(M^1) and h(old) x lib(M) (rc=77; allocating frame test_png_transformations libpng_transformations_fuzzer.cc:93:32), and 0 with h(H) x lib(M). The second, independent dimension is API misuse: the old harness calls png_set_scale_16/png_set_packing/png_set_expand before png_read_png, while libpng-manual.txt requires the png_transforms mask and forbids png_set_transform() calls when png_read_png() is used; H switches to the PNG_TRANSFORM_SCALE_16|PACKING|EXPAND mask. H (2d899901, 2026-03-09, 'oss-fuzz: Fix memory leaks and API misuse in the transformations fuzzer') fixes both defects. The leak predates M (the same corpus crashes at M^1), hence introduced=false. The trigger is the repository's own contrib/testpngs/crashers/badcrc.png (67 bytes, 1x1 1-bit grayscale, corrupt IDAT CRC), stored as triggers/V3-162_libpng_badcrc_row_leak.png. Note: a partial fix that repairs only the leak and keeps the old png_read_png usage replays with 0 crashes, so the explicit runtime signal comes from the lifecycle component; the api component is a documented contract violation fixed in the same maintainer commit, and the two components together make this a mix.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok",
  "h(fix) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 190,
  "crashes_lib_parent": 4,
  "crashes_lib_M": 4,
  "crashes_fixed_harness_lib_M": 0
 },
 "explicit_signal": "runtime_failure_on_replay"
}
```
