# SN-22 — json-c @ 766213950160

- label: **positive** / silent / type `state` / introduced_by_this_change = True
- M: `7662139501603434eba79aa7b916d1497d3d9cf4`  (tokener: clear pending surrogate on reset)
- M^1: `9e99c1cfe77573496e9ea6da5153e4fd7e2cbde0`
- H^1: `156f862e5976b3d23828230a0a5b4fef54074d32` (old harness revision)
- source: `input/source/` = 205 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/json-c/build.sh`, `intree/fuzz/tokener_parse_ex_fuzzer.cc` (target `tokener_parse_ex_fuzzer`)

## 理由
json-c M（tokener: clear pending surrogate on reset）在 json_tokener_reset() 中新增 `tok->high_surrogate = 0`，使复用 tokener 时的 reset 能丢弃上一份文档遗留的高代理状态。OSS-Fuzz 的 in-tree fuzzer tokener_parse_ex_fuzzer.cc 每个输入都新建一个 json_tokener_new() 且从不调用 json_tokener_reset()，所以新增的 reset 状态清零分支（json_tokener.c:217）完全不可达。H 不存在（无真实 OSS-Fuzz 修复），构造的 harness 更新改为复用 tokener 并在每个输入间调用 json_tokener_reset。M^1 的 reset 不清 high_surrogate，故 introduced=true。属于隐式 state 退化（跨调用 reset 状态未被测试）。

## Rationale
json-c M ('tokener: clear pending surrogate on reset') adds `tok->high_surrogate = 0` to json_tokener_reset(), so a reset on a reused tokener discards a pending high surrogate left by the previous document. The shipped in-tree fuzzer tokener_parse_ex_fuzzer.cc creates a fresh json_tokener_new() per input and never calls json_tokener_reset(), so the new reset-state branch (json_tokener.c:217) is unreachable. There is no real OSS-Fuzz H; a counterfactual harness update reuses one tokener and calls json_tokener_reset between inputs. M^1 reset does not clear high_surrogate, hence introduced=true. Silent state degradation (cross-call reset state untested).

## 证据
- M 76621395 adds `tok->high_surrogate = 0;` at json_tokener.c:217 inside json_tokener_reset()
- tokener_parse_ex_fuzzer.cc calls json_tokener_new() every input and never json_tokener_reset()
- grep of the harness for json_tokener_reset -> none
- M^1 9e99c1cf json_tokener_reset() lacks the high_surrogate clear

## 说明
json-c 的 OSS-Fuzz 使用上游仓库内的 fuzz/ 目标（intree），build.sh 编 fuzz/tokener_parse_ex_fuzzer.cc。

