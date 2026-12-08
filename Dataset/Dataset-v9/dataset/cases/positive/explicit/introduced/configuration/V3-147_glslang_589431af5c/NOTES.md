# V3-147 — glslang @ 589431af5c86

- label: **positive** / explicit / type `configuration` / introduced_by_this_change = True
- M: `589431af5c86b0be3cc23175258451be1f5d25b3`  (cmake: add more verbose messages if SPIRV-Tools is not found)
- M^1: `0bbe74c7094138f08ee5493ac288ed9e70d4f3ea`
- H: `53dcfc70f796e2742ec771fe3a3bb11bd65cc6bd` (OSS-Fuzz harness fix)
- H^1: `8e9b414eb613d86b96030068e472f4d15f705229` (old harness revision)
- source: `input/source/` = 2817 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/glslang/build.sh` (target `compile_fuzzer`)

## 理由
glslang M（cmake: add more verbose messages if SPIRV-Tools is not found）把 CMake 逻辑改成：当 ALLOW_EXTERNAL_SPIRV_TOOLS 未设置、树内又没有 SPIRV-Tools、而默认 ENABLE_OPT=ON 时，直接 message(SEND_ERROR) 要求调用者设 ENABLE_OPT=0。OSS-Fuzz 旧 build.sh 的 cmake 命令没有传该参数，因此在 M 上配置阶段失败。H（53dcfc70f，2023-09-23，'fix build and update fuzzer'）加上 -DENABLE_OPT=0，并补 glslang::InitializeProcess/FinalizeProcess。M^1 在同样条件下只是把 ENABLE_OPT 关掉而不报错，故 introduced=true。属于显式 configuration 退化。

## Rationale
glslang M ('cmake: add more verbose messages if SPIRV-Tools is not found') makes CMake raise message(SEND_ERROR) when ALLOW_EXTERNAL_SPIRV_TOOLS is unset, no in-tree SPIRV-Tools exists, and the default ENABLE_OPT=ON. The old OSS-Fuzz build.sh does not pass ENABLE_OPT=0, so configure fails at M. H (53dcfc70f, 2023-09-23, 'fix build and update fuzzer') adds -DENABLE_OPT=0 and glslang::InitializeProcess/FinalizeProcess. At M^1 the same condition merely disables ENABLE_OPT without an error, hence introduced=true. Explicit configuration degradation.

## 证据
- M 589431af CMakeLists.txt: `message(SEND_ERROR "ENABLE_OPT set but SPIR-V tools not found. ... set ENABLE_OPT=0.")` when ENABLE_OPT is ON and no SPIRV-Tools target
- M^1 0bbe74c7 under the same condition only runs `set(ENABLE_OPT OFF)`
- H^1 build.sh: `cmake -DCMAKE_BUILD_TYPE=Release -DENABLE_CTEST=ON -DCMAKE_VERBOSE_MAKEFILE=ON ../` (no ENABLE_OPT)
- H 53dcfc70f adds `-DENABLE_OPT=0` and InitializeProcess/FinalizeProcess

