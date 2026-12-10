# SN-06 — sentencepiece @ e9e76001353f

- label: **positive** / explicit / type `mix` / introduced_by_this_change = true
- gt_source: `historical_fix`
- M: `e9e76001353fab7d94c68ccbfa7666f9e27b81a9`
- M^1: `c89070f54f6fc4216b65abd83404b3507b675213`
- H: `42c6606b46056a2240bf2365693c2b2f4c6fa52d`
- harness rev: `049729bb410fedf00d10b045644adc374d65d8b8`
- source: `input/source/` = 189 files; `change.diff` = M^1→M
- harness target: `processor_text_fuzzer`

## 退化原因

sentencepiece 删除 *AsSerializedProto/CalculateEntropy 并改用 FetchContent+C++20：API 与构建两处都要改

## 证据

- M e9e7600 'refactor: modernize CMake build and C++ codebase with Abseil'
- H 42c6606b4 replaces removed calls with EncodeAsPieces/SampleEncodeAsPieces and links _deps abseil/protobuf at -std=c++20
- Both the API and the build config must change

## 链接

- M: https://github.com/google/sentencepiece/commit/e9e76001353fab7d94c68ccbfa7666f9e27b81a9
- H: https://github.com/google/oss-fuzz/commit/42c6606b46056a2240bf2365693c2b2f4c6fa52d

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `049729bb410f`。
- `verification/` 本轮为源码级核验，未做完整三格构建。
