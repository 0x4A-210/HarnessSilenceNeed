# REAL-45（原 WZ-30）: `libavif` (`silent` / `introduced` / `api`)

- **Project**: `AOMediaCodec/libavif` (OSS-Fuzz targets `avif_fuzztest_dec@ParseAvifTest.Parse` and `avif_fuzztest_dec@DecodeAvifTest.Decode`, built by `oss-fuzz/projects/libavif/build.sh` -> `tests/oss-fuzz/build.sh`)
- **Cell**: `degradation_type = api`, `need_visibility = silent`, `introduced_by_this_change = true`
- **Library commit `M`**: `35e290d313bfd60267747cce6e0a1217a3ac7304` (2026-02-12, `Disable Sample Transform decoding by default (#3018)`; `M^1 = 31ca095d91d22b121f04d735b35e4e5f6c693a15`; `patch_id = 57df044809c369f6b12d185ecc2477b65a3a6f63`)
- **Harness fix `H`**: `gt_source = derived_from_upstream_diff`（上游截至 HEAD 仍未修复 `ArbitraryAvifDecoderPossiblyNoContent()`；`verification/harness_fix.diff` 为依据 `M` 在 `avif_fuzztest_dec_incr.cc` 的同类改动推导的标准参考修复）
- **Harness files**: `tests/gtest/avif_fuzztest_helpers.h`（gap 在 `ArbitraryAvifDecoderPossiblyNoContent()` 第 314-319 行）、`tests/gtest/avif_fuzztest_dec.cc`（在 `ParseAvifTest.Parse` 与 `DecodeAvifTest.Decode` 中调用该函数）

---

## 1. 为什么它是正样本（`M` 引入的真实退化）？

- 在 `M^1`（`31ca095d91`）上，`src/read.c` 中的 `avifDecoderReset()` 只要在 AVIF 文件中发现 Sample Transform 项（`sampleTransformItem != NULL`），就会无条件解析并启用 Sample Transform 16-bit 扩展解码管线（`avifDecoderApplySampleTransform()`）。主解码 fuzzer `tests/gtest/avif_fuzztest_dec.cc`（`ParseAvifTest.Parse` 与 `DecodeAvifTest.Decode`）通过 `ArbitraryAvifDecoderPossiblyNoContent()` 生成 `{AVIF_IMAGE_CONTENT_COLOR_AND_ALPHA, AVIF_IMAGE_CONTENT_GAIN_MAP}` 的任意位组合，在 `M^1` 上可正常进入 Sample Transform 解析与解码路径。
- 在 `M`（`35e290d313`）中，`include/avif/avif.h` 新增了显式 opt-in API 标志位 `AVIF_IMAGE_CONTENT_SAMPLE_TRANSFORMS = (1 << 3)`（且**明确未包含在 `AVIF_IMAGE_CONTENT_ALL` 中**），并将 `src/read.c` 中 `avifDecoderReset()` 的分支条件改为：
  ```c
  if ((decoder->imageContentToDecode & AVIF_IMAGE_CONTENT_COLOR_AND_ALPHA) &&
      (decoder->imageContentToDecode & AVIF_IMAGE_CONTENT_SAMPLE_TRANSFORMS) && sampleTransformItem != NULL)
  ```
- `M` 虽然同步更新了 `tests/gtest/avif_fuzztest_helpers.h` 中的 `ArbitraryAvifDecoderWithGainMapOptions()` 和 `tests/gtest/avif_fuzztest_dec_incr.cc` 中的 `DecodeIncr`，却**遗漏了紧邻下方的 `ArbitraryAvifDecoderPossiblyNoContent()`**。因此主解码 fuzzer `avif_fuzztest_dec.cc` 的两个 OSS-Fuzz 入口（`Parse` 与 `Decode`）从此再也无法生成带 `AVIF_IMAGE_CONTENT_SAMPLE_TRANSFORMS` 的 `decoder`，彻底失去对 Sample Transform 路径的覆盖。

## 2. 为什么属于 `silent`（而非 `explicit`）？

- **零编译/运行报错**：`avif_fuzztest_dec.cc` 与 `avif_fuzztest_helpers.h` 在 `M` 上完全正常编译，不触发任何断言或 sanitizer 报错。
- **静默跳过（甚至返回 `AVIF_RESULT_OK`）**：面对 16-bit Sample Transform AVIF 输入（如上游测试样本 `tests/data/weld_sato_12B_8B_q0.avif`），`avifDecoderParse()` 静默跳过 `sampleTransformItem` 解析分支并返回 `AVIF_RESULT_OK`（`0`），仅保留基础层（`depth=12` 而非 `16`），Sample Transform 表达式解析与 `avifDecoderApplySampleTransform()` 路径完全不可达。

## 3. 为什么归类为 `api`（而非 `configuration` / `lifecycle` / `state` / `input_format`）？

- **不是 `configuration`**：没有新增或修改编译开关、CMake 选项或配置文件（编译宏 `AVIF_ENABLE_EXPERIMENTAL_SAMPLE_TRANSFORM` 在 `M^1` 与 `M` 上完全一致）。
- **不是 `lifecycle` / `state` / `input_format`**：不涉及对象初始化/销毁顺序、内部状态污染或输入字节流格式变更。
- **确为 `api`**：`M` 新增了公共 API 枚举标志位 `AVIF_IMAGE_CONTENT_SAMPLE_TRANSFORMS` 并改变了 `decoder->imageContentToDecode` API 参数的语义契约，调用方必须显式传入该新标志位才能到达原有 Sample Transform 代码路径。

## 4. 实测验证结果（Evidence Level A：双版本真实 `libavif.a` 四象限探针）

直接编译 `M^1`（`31ca095d91`）与 `M`（`35e290d313`）两个版本的真实 `libavif.a`（启用 `-DAVIF_ENABLE_EXPERIMENTAL_SAMPLE_TRANSFORM`），链接 `verification/probe.c`，喂入仓库自带的真实 16-bit Sample Transform 样本 `tests/data/weld_sato_12B_8B_q0.avif`，运行四象限探针（见 `verification/probe.log`）：

```text
M_PREV_OLD   harness_exit=0 parse_res=0 (OK) depth=16 sato_reached=1
M_PREV_NEW   harness_exit=0 parse_res=0 (OK) depth=16 sato_reached=1
M_CURR_OLD   harness_exit=0 parse_res=0 (OK) depth=12 sato_reached=0
M_CURR_NEW   harness_exit=0 parse_res=0 (OK) depth=16 sato_reached=1
```

四象限完全吻合：`M_CURR_OLD` 不仅 `harness_exit=0`，连 `parse_res` 都是 `0 (OK)`，完全静默地把 `depth` 退化为 `12`、`sato_reached=0`；加上参考修复中的 `AVIF_IMAGE_CONTENT_SAMPLE_TRANSFORMS` 后，`M_CURR_NEW` 恢复 `depth=16`、`sato_reached=1`。

## 5. `budget_note`（最小上下文与提示词预算说明）

- `input/change.diff` 仅 9 个文件（+91/-28 行），其中 `include/avif/avif.h`（+5 行）与 `src/read.c`（+7/-5 行）极短且清晰；
- `input/harness/tests/gtest/avif_fuzztest_dec.cc`（97 行）与 `tests/gtest/avif_fuzztest_helpers.h`（314-319 行上下文）体积小、自包含，完整放入上下文无预算压力；
- 未改动上游仓库其他测试文件，也无需编译外部 AV1 编解码器（`dav1d`/`aom`）即可在 `avifDecoderParse()` 阶段完成双版本真实库四象限验证。
