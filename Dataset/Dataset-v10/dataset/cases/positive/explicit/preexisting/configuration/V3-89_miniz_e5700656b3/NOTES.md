# V3-89 — miniz @ e5700656b34b

- label: **positive** / explicit / type `configuration` / introduced_by_this_change = False
- change: https://github.com/richgel999/miniz/commit/e5700656b34b732f8d4e5df87cb0de00a6c8f319 (Merge pull request #287 from Wertzui123/Wertzui123-patch-1)
- origin: real_commit; route: fix_anchored; gt: oss_fuzz_fix
- harness: intree ['tests/ossfuzz.sh'] (target `compress_fuzzer`)
- fix H: https://github.com/richgel999/miniz/commit/16413c213de38e703d883006193734e8b1178d5d

## 理由
本次提交 M（e570065，Merge PR #287，miniz_zip.c 3 行）是真实的库代码改动。但 miniz 的 oss-fuzz harness（tests/ossfuzz.sh）自库提交 05ab4dc（2023-11-19，Add some catch2 tests）起就无法完成构建：该库提交新增 tests/main.cpp 并默认打开 CMake 的 BUILD_TESTS，而 ossfuzz.sh 的 cmake 调用没有关掉 tests，于是 catch_tests/main.cpp 被编译，它经 miniz.h 引入需要生成的 miniz_export.h，在 oss-fuzz 构建环境里该文件不存在，编译直接失败，任何 fuzzer 都不会产出。因此在 M^1 和 M 都编译失败，属于早于本次改动的显式 configuration 退化（库侧构建配置/布局变化打断 harness）。维护者在 H（16413c2，2024-01-06 合入的 PR #299，fix OSS-Fuzz build）里生成 miniz_export.h 并加 -DBUILD_TESTS=OFF 后，针对 lib(M) 恢复构建。

## Rationale
Commit M is a real library change (e570065, PR #287, three lines in miniz_zip.c). But miniz's oss-fuzz harness (tests/ossfuzz.sh) has not built since library commit 05ab4dc (2023-11-19, 'Add some catch2 tests'): that commit adds tests/main.cpp and turns CMake BUILD_TESTS on by default, while ossfuzz.sh invokes cmake without disabling tests. The build then also compiles catch_tests, whose main.cpp includes miniz.h, and miniz.h includes the generated 'miniz_export.h' that the oss-fuzz configuration never generates -> compile failure, no fuzzer produced. The break is therefore pre-existing at both M^1 and M: a library-side build layout/default change that broke the harness build. H (merged as 16413c2, 2024-01-06, PR #299 from DavidKorczynski/fix-fuzzer-build) generates miniz_export.h in the harness and adds -DBUILD_TESTS=OFF, restoring the build against lib(M).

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
