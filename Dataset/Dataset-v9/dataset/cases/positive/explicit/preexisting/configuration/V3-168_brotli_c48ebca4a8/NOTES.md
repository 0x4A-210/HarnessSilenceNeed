# V3-168 — brotli @ c48ebca4a8d8

- label: **positive** / explicit / type `configuration` / introduced_by_this_change = False
- change: https://github.com/google/brotli/commit/c48ebca4a8d852eae4a6f1c7609878a784649f41 (Fix bazel build (#989))
- origin: real_commit; route: fix_anchored; gt: oss_fuzz_fix
- harness: oss ['projects/brotli/build.sh'] (target `decode_fuzzer`)
- fix H: https://github.com/google/oss-fuzz/commit/06702d5c91bbb510e6cda52c3156cd8e21822d89

## 理由
本样例是非本次引入（preexisting）的显式 configuration 退化。窗口起点 W0=641bec0e30（2022-12-16，'CMake: Allow using BUILD_SHARED_LIBS to choose static/shared libs'）是 brotli 库侧的真实提交：它把原来的 *-static 显式目标删掉，改成用 BUILD_SHARED_LIBS 开关在 add_library(brotlidec ...)/add_library(brotlicommon ...) 上选静态或动态，默认 BUILD_SHARED_LIBS=ON，于是 brotlidec-static/brotlicommon-static 这两个 target 不再存在。而 oss-fuzz 的 projects/brotli/build.sh（本样例固定在 d277b01ed，即修复提交 06702d5c9 之前、date(M) 当时生效的版本）仍然 `make brotlidec-static` 并链接 `./libbrotlidec-static.a ./libbrotlicommon-static.a`，从 W0 起 make 不再产出这两个归档，链接报 `clang++: error: no such file or directory: './libbrotlidec-static.a'` 与 `'./libbrotlicommon-static.a'`，fuzz 目标无产出。本样例的 M=c48ebca（2022-12-20，'Fix bazel build'）只改 java/BUILD 系列，与构建缺口无关；父提交 M^1=9b53703 同样是 CMake 侧改动。因此 M 之前和之后 harness 都编不过，退化早于本次 diff，属于非本次引入的显式 configuration 退化。维护者 H=06702d5c9（2022-12-20，'Fix brotli build (#9247)'）把 cmake 改为 -DBUILD_SHARED_LIBS=OFF、目标改为 brotlidec/brotlicommon 静态库，打上 H 后同一 lib(M) 构建成功。构建矩阵逐条实测：h(旧)×lib(W0^1=3914999) ok；h(旧)×lib(W0=641bec0) 失败；h(旧)×lib(M^1=9b53703) 失败；h(旧)×lib(M=c48ebca) 失败；h(H)×lib(M) ok。

## Rationale
This is a pre-existing explicit configuration degradation. Window start W0 = 641bec0e30 (2022-12-16, 'CMake: Allow using BUILD_SHARED_LIBS to choose static/shared libs'), a real brotli commit that removed the explicit *-static targets and switched to BUILD_SHARED_LIBS (default ON) on add_library(brotlidec ...)/add_library(brotlicommon ...), so the brotlidec-static/brotlicommon-static targets no longer exist. The oss-fuzz projects/brotli/build.sh (pinned here at d277b01ed, the version in effect at date(M), before the fix 06702d5c9) still runs `make brotlidec-static` and links `./libbrotlidec-static.a ./libbrotlicommon-static.a`; from W0 onward make produces no such archives and the fuzzer link fails with "clang++: error: no such file or directory: './libbrotlidec-static.a'" and "'./libbrotlicommon-static.a'". M = c48ebca (2022-12-20, 'Fix bazel build') only changes java/BUILD files, and its parent M^1 = 9b53703 is likewise a CMake-only commit; the harness fails to build both before and after M, so the degradation predates this diff (pre-existing). Maintainer H = 06702d5c9 (2022-12-20, 'Fix brotli build (#9247)') sets -DBUILD_SHARED_LIBS=OFF and links the now-static brotlidec/brotlicommon, after which lib(M) builds. The build matrix was measured row by row: h(old) x lib(W0^1=3914999) ok; h(old) x lib(W0=641bec0) fail; h(old) x lib(M^1=9b53703) fail; h(old) x lib(M=c48ebca) fail; h(H) x lib(M) ok.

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
