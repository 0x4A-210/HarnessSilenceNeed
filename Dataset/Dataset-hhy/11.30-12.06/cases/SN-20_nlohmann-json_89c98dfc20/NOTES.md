# SN-20 — nlohmann-json @ 89c98dfc20be

- label: **positive** / silent / type `configuration` / introduced_by_this_change = True
- M: `89c98dfc20bebfaeafe779567709d19ce3b2fdd7`  (:sparkles: add option to process binary subtypes in CBOR)
- M^1: `51a98800223ac5007d532d61c4a8145b5e358d94`
- H^1: `156f862e5976b3d23828230a0a5b4fef54074d32` (old harness revision)
- source: `input/source/` = 944 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/json/build.sh`, `intree/test/src/fuzzer-parse_cbor.cpp` (target `fuzzer-parse_cbor`)

## 理由
nlohmann M（add option to process binary subtypes in CBOR）在 cbor_tag_handler_t 中新增 `store` 值，用于把 CBOR binary subtype 存入 binary_t。OSS-Fuzz 的 in-tree fuzzer-parse_cbor.cpp 只以默认 handler 调用 json::from_cbor，从未传 store，所以 binary_reader.hpp:759 的新分支和 set_subtype 路径完全不可达。H 不存在（该缺口由构造的 harness 更新覆盖）。M^1 没有 store 分支，故 introduced=true。属于隐式 configuration（运行期选项从未设置）。

## Rationale
nlohmann M ('add option to process binary subtypes in CBOR') adds `cbor_tag_handler_t::store`, which stores a CBOR binary subtype into a binary_t. The in-tree OSS-Fuzz fuzzer-parse_cbor.cpp calls json::from_cbor with the default handler and never passes store, so the new branch at binary_reader.hpp:759 and binary_t::set_subtype are unreachable. There is no OSS-Fuzz H; a counterfactual harness update covers it. M^1 has no store branch, hence introduced=true. Silent configuration degradation (a runtime option the harness never sets).

## 证据
- M 89c98dfc adds `store` to cbor_tag_handler_t and the `case cbor_tag_handler_t::store:` block at include/nlohmann/detail/input/binary_reader.hpp:759
- fuzzer-parse_cbor.cpp calls `json::from_cbor(vec1)` / `from_cbor(vec2)` without a tag-handler argument
- grep of the harness for cbor_tag_handler_t::store -> none
- M^1 51a98800 has no store value in the enum


- harness 位置：OSS-Fuzz 项目 `projects/json` 的 build.sh 调用上游 `test/src/fuzzer-*.cpp`；这些 in-tree fuzzer 已放在 `input/harness/oss-fuzz/intree/test/src/`，`event_file` 指向 `fuzzer-parse_cbor.cpp`。
