# SN-14 — llamacpp @ 7eee341bee09

- label: **positive** / explicit / type `api` / introduced_by_this_change = True
- M: `7eee341bee09957139789c2d828995953f0fc7ff`  (common : use common_ prefix for common library functions)
- M^1: `0e9f760eb12546704ef8fa72577bc1a3ffe1bc04`
- H: `7a00481cad92950ac7df4341bfd6d571e9070e70` (OSS-Fuzz harness fix)
- H^1: `14cf29e5d56ef94cd6a31c96bbeeaf56e75aeac4` (old harness revision)
- source: `input/source/` = 988 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/llamacpp/fuzzers/fuzz_tokenizer.cpp`, `projects/llamacpp/build.sh` (target `fuzz_tokenizer`)

## 理由
llama.cpp M（common: use common_ prefix for common library functions）把 common 库的公共符号统一改名：gpt_params→common_params、llama_*_from_gpt_params→common_*_to_llama、llama_tokenize/detokenize→common_tokenize/detokenize。OSS-Fuzz 旧 fuzz_tokenizer.cpp/fuzz_inference.cpp 仍使用旧名，在 M 上编译失败；H（7a00481ca，2024-10-13，'fix build'）同步改名。M^1 上旧名仍存在，故 introduced=true。属于显式 api 退化。

## Rationale
llama.cpp M ('common: use common_ prefix for common library functions') renames the common-library API: gpt_params -> common_params, llama_*_from_gpt_params -> common_*_to_llama, llama_tokenize/detokenize -> common_tokenize/detokenize. The old OSS-Fuzz fuzz_tokenizer.cpp/fuzz_inference.cpp still call the old names and fail to compile at M; H (7a00481ca, 2024-10-13, 'fix build') updates the call sites. The old names still exist at M^1, hence introduced=true. Explicit api degradation.

## 证据
- M 7eee341b renames gpt_params -> common_params and llama_tokenize/detokenize -> common_tokenize/detokenize in common/common.h
- H^1 fuzz_tokenizer.cpp calls llama_tokenize/llama_detokenize; fuzz_inference.cpp calls llama_model_params_from_gpt_params
- H 7a00481ca switches to common_tokenize/common_detokenize and common_model_params_to_llama/common_context_params_to_llama
- M^1 0e9f760e still has the old gpt_params/llama_* names

