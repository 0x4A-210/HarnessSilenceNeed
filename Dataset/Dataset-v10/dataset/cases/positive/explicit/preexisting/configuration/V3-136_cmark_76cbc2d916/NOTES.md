# V3-136 — cmark @ 76cbc2d9162c

- label: **positive** / explicit / type `configuration` / introduced_by_this_change = False
- change: https://github.com/commonmark/cmark/commit/76cbc2d9162c1154327a746b8ad0d3f1a72b1b30 (inlines: Fix quadratic behavior in S_insert_emph)
- origin: real_commit; route: fix_anchored; gt: oss_fuzz_fix
- harness: oss ['projects/cmark/build.sh'] (target `cmark_fuzzer`)
- fix H: https://github.com/google/oss-fuzz/commit/b487d00d7df5d04f1f9ebea19eabeef9163b63fd

## 理由
本样例是非本次引入（preexisting）的显式 configuration 退化。窗口起点 W0=e75a3f0（2024-01-11，'build: Update libFuzzer build'）是 cmark 库侧的真实提交：它把 test/cmark-fuzz.c 移到 fuzz/cmark-fuzz.c、把 test/fuzzing_dictionary 移到 fuzz/dictionary，并相应改写 CMakeLists/Makefile；但 oss-fuzz 的 projects/cmark/build.sh（本样例固定在 ef16069b5，即修复提交 b487d00d7 的父提交）仍按旧路径 `-c test/cmark-fuzz.c` 编译、`cp test/fuzzing_dictionary $OUT/cmark.dict`，于是从 W0 起所有 fuzz 目标都无法编译——编译日志为 `clang: error: no such file or directory: 'test/cmark-fuzz.c'`、`clang: error: no input files`、`clang++: error: no such file or directory: 'cmark_fuzzer.o'`。本样例的 M=76cbc2d（2024-01-15，'inlines: Fix quadratic behavior in S_insert_emph'）只改 src/inlines.c 与 test/pathological_tests.py，与构建缺口无关；它的父提交 M^1=b69051f 同样只改 src/blocks.c、src/node.h 与 test/pathological_tests.py。因此 M 之前和之后 harness 都编不过，退化早于本次 diff，属于非本次引入的显式 configuration 退化（GT 中同类语义见 V3-03 jq：库把文件移走后 oss-fuzz build.sh 仍引用旧路径）。维护者 H=b487d00d7（2024-01-17，'cmark: Update paths in build.sh (#11480)'）把两处路径分别改为 fuzz/cmark-fuzz.c 与 fuzz/dictionary；打上 H 后同一 lib(M) 构建成功。构建矩阵已逐条实测：h(旧)×lib(W0^1=954e59f) ok；h(旧)×lib(W0=e75a3f0) 失败；h(旧)×lib(M^1=b69051f) 失败；h(旧)×lib(M=76cbc2d) 失败；h(H)×lib(M) ok。固定在 oss-fuzz 修订 ef16069b5 的 build.sh 与 2024-01-15（即 date(M^1) 与 date(M)）当时在用的 oss 修订 5e5d6c160 中的 build.sh 逐字节相同（git diff 为空），说明本样例用的正是当时实际生效的构建脚本。

## Rationale
This is a pre-existing explicit configuration degradation. Window start W0 = e75a3f0 (2024-01-11, 'build: Update libFuzzer build'), a real library-side cmark commit that moved test/cmark-fuzz.c to fuzz/cmark-fuzz.c and test/fuzzing_dictionary to fuzz/dictionary (with matching CMakeLists/Makefile edits). The oss-fuzz project file projects/cmark/build.sh (pinned here at ef16069b5, the parent of the fix commit b487d00d7) still builds with the old paths: `$CC ... -c test/cmark-fuzz.c` and `cp test/fuzzing_dictionary $OUT/cmark.dict`, so every fuzz target is unbuildable from W0 onward, with the build log showing `clang: error: no such file or directory: 'test/cmark-fuzz.c'`, `clang: error: no input files` and `clang++: error: no such file or directory: 'cmark_fuzzer.o'`. M = 76cbc2d (2024-01-15, 'inlines: Fix quadratic behavior in S_insert_emph') only changes src/inlines.c and test/pathological_tests.py and is unrelated to the build gap; its parent M^1 = b69051f likewise only changes src/blocks.c, src/node.h and test/pathological_tests.py. The harness therefore fails to build both before and after M; the degradation predates this diff and is pre-existing (the same semantics as GT V3-03 for jq, where a library move left the oss-fuzz build script pointing at old paths). Maintainer H = b487d00d7 (2024-01-17, 'cmark: Update paths in build.sh (#11480)') replaces the two paths with fuzz/cmark-fuzz.c and fuzz/dictionary, after which lib(M) builds successfully. The build matrix was measured row by row: h(old) x lib(W0^1=954e59f) ok; h(old) x lib(W0=e75a3f0) fail; h(old) x lib(M^1=b69051f) fail; h(old) x lib(M=76cbc2d) fail; h(H) x lib(M) ok. The pinned oss-fuzz revision ef16069b5 carries a build.sh byte-identical to the one at oss revision 5e5d6c160 in use on 2024-01-15 (the dates of M^1 and M); `git diff` between the two files is empty, so the sample uses the build script actually in effect at the time.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(W0^1)": "ok",
  "h(M^1) x lib(W0)": "fail",
  "h(M^1) x lib(M^1)": "fail",
  "h(M^1) x lib(M)": "fail",
  "h(fix) x lib(M)": "ok"
 },
 "explicit_signal": "compile_failure"
}
```
