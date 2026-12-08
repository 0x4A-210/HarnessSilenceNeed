# V3-58 — lz4 @ c842bb687398

- **阳性 · 隐式 · `configuration` · 本次引入**
- 标签值为 `positive / silent / configuration / introduced_by_this_change=true`。
- 目标为 `compress_frame_fuzzer`，入口为 `ossfuzz/compress_frame_fuzzer.c`。
- 静态复核以库源码与父提交差异为依据。发现路径为 `forward_scan`，变更来源为 `real_commit`，判定依据为 `static_analysis`。

## 理由

现有 compress_frame_fuzzer 从输入生成压缩偏好，将同一组参数交给 LZ4F_compressFrameBound 和 LZ4F_compressFrame（ossfuzz/compress_frame_fuzzer.c:43–63）。生成器用 ossfuzz/fuzz_data_producer.c:52–70 将 blockSizeID 限制为默认值或合法块大小，后续容量检查也复用这组偏好。父提交先让 LZ4F_optimalBSID 按输入长度选择块大小，导致某些非法请求在校验前已被归一为合法值。本次在 lib/lz4frame.c:600–603 调整处理顺序，先拒绝非法请求，再做归一化。当前目标可覆盖合法配置和目标缓冲区容量检查，但输入变化无法让生成器交出非法 blockSizeID。因此应判阳性、隐式、configuration、本次引入。原回放在校验行记录 10360 次命中，只证明现有配置执行到了校验。拒绝分支的独立覆盖和反事实对照尚未运行。

## Rationale

The existing compress_frame_fuzzer derives preferences from the input and passes them to LZ4F_compressFrameBound and LZ4F_compressFrame (ossfuzz/compress_frame_fuzzer.c:43–63). The generator supplies only the default or a valid blockSizeID (ossfuzz/fuzz_data_producer.c:52–70), and the capacity checks reuse those preferences. In the parent version, selecting a block size based on input length first could normalize an invalid request into a valid size. This change validates the original request before normalization (lib/lz4frame.c:600–603). The harness can still drive legal configurations and capacity checks, but its parameter domain cannot exercise the new rejection branch. The gap is positive, silent, configuration, and introduced by this change. The recorded 10,360 hits on the validation line establish execution of the check under the current preferences. Branch-specific and counterfactual coverage were not run.

## 验证记录

- 原构建记录的两组组合均成功，原回放共 2071 个输入，两侧均无崩溃。
- 原覆盖记录只测量 `lib/lz4frame.c:600`，共命中 10360 次。拒绝分支尚无独立覆盖记录。
- 反事实覆盖验证尚未运行。详细记录见 [experiments.json](verification/experiments.json)。

[上游提交](https://github.com/lz4/lz4/commit/c842bb68739803f3b1ad4a611aa8a54fbc8a2ec9) · [父提交](https://github.com/lz4/lz4/commit/ba908d471b000c5765eaf149c343a5b3b057b306)
