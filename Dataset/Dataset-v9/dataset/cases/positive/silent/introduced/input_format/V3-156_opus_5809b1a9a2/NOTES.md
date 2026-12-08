# V3-156 — opus @ 5809b1a9a252

- label: **positive** / silent / type `input_format` / introduced_by_this_change = True
- M: `5809b1a9a2522f813cc67aa56617617f27c3a583`  (Use float atan temporarily for QEXT)
- M^1: `01fa486f30c80cf6122b4f11995bc247bb0944ef`
- H: `518aaf109a34a8ac688b8738630f6326f8654d5e` (OSS-Fuzz harness fix)
- H^1: `2d11ab3ef9d36e0a7e92930c32ad84872ce31d49` (old harness revision)
- source: `input/source/` = 723 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/opus/build.sh`, `projects/opus/opus_multistream_decode_fuzzer.cc` (target `opus_multistream_decode_fuzzer`)

## 理由
opus M（Use float atan temporarily for QEXT）引入 QEXT（quadratic extension）包处理：celt_decoder.c 的 qext_bytes/扩展迭代、celt_encoder.c 的 enable_qext 等。OSS-Fuzz 旧 opus_multistream_decode_fuzzer 只采样 8/12/16/24/48 kHz，且只构建 floating/fixed 变体（没有 --enable-qext），因此从不产生 96 kHz 的 QEXT 流，QEXT 解码路径（qext_bytes 循环、late-frame 解码）没有有效输入。H（518aaf109，2025-04-04，'Add the opus qext ossfuzz test cases'）引入 opus_ossfuzz_utils.h 的 ARG_QEXT(96)、在采样率表中加入 96 kHz，并新增 floating_qext/fixed_qext（--enable-qext）构建。M^1 没有 QEXT 代码，故 introduced=true。属于隐式 input_format 退化。

## Rationale
opus M ('Use float atan temporarily for QEXT') introduces QEXT (quadratic extension) packet handling in celt_decoder.c (qext_bytes/extension iteration) and celt_encoder.c (enable_qext). The old OSS-Fuzz opus_multistream_decode_fuzzer samples only 8/12/16/24/48 kHz and is built only as floating/fixed variants (no --enable-qext), so it never produces a 96 kHz QEXT stream and the QEXT decode path gets no valid input. H (518aaf109, 2025-04-04, 'Add the opus qext ossfuzz test cases') adds opus_ossfuzz_utils.h (ARG_QEXT(96)), appends 96 kHz to the sampling-rate lists, and adds floating_qext/fixed_qext builds via --enable-qext. M^1 has no QEXT code, hence introduced=true. Silent input_format degradation.

## 证据
- M 5809b1a9 introduces QEXT handling; celt_decoder.c:1016 `int qext_bytes=0;`, celt_encoder.c:85 `int enable_qext;`
- H^1 opus_multistream_decode_fuzzer.cc picks frequency from {8,12,16,24,48} kHz only, and H^1 build.sh builds only floating/fixed (no --enable-qext); QEXT path not reached
- H 518aaf109 adds opus_ossfuzz_utils.h with ARG_QEXT(96), appends 96 kHz to the sampling-rate lists, and adds floating_qext/fixed_qext builds via --enable-qext


- harness 位置：OSS-Fuzz build.sh 编译上游 `tests/$fuzzer.cc`（目标 `opus_multistream_decode_fuzzer`，产物 `$OUT/opus_multistream_decode_fuzzer_{floating,fixed}`）。
