# V3-149 — quickjs @ 3b45d155c77b

- label: **positive** / silent / type `input_format` / introduced_by_this_change = False
- M: `3b45d155c77bbdfe9177b1e03db830d2aff0b2a8`  (Fix endianness handling in js_dataview_getValue / js_dataview_setValue)
- M^1: `653b2276cbc606e1f883af5a0d82f2677327ea7a`
- H: `f0dd7af07f2e7d707b64c31ae1c8076266f56f32` (OSS-Fuzz harness fix)
- H^1: `1af44a2ac4fa1c6fd3a91753bbe05d3c61db53e4` (old harness revision)
- source: `input/source/` = 65 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/quickjs/fuzz_eval.c` (target `fuzz_eval`)

## 理由
OSS-Fuzz 的旧 fuzz_eval.c 在调用 JS_Eval 前检查 `Data[Size-1] == 0`，否则直接 return；libFuzzer 生成的输入几乎不会以 NUL 结尾，所以整个求值路径从未被走到。H（f0dd7af07，2024-03-25）改为分配 Size+1 字节、补 NUL 后对 Size 字节调用 JS_Eval。该缺陷自 harness 创建起就存在，与本次库变更 M 无关（M 只修正 DataView 端序），故 introduced_by_this_change=false。用 gcov 实测：h(M^1)/h(M) 下 JS_EvalThis/JS_Eval/JS_EvalInternal 命中 0 次，h(fix) 下分别命中 5 次；M^1 上同样为 0，证明缺口在变更前已存在。属于隐式 input_format 退化。

## Rationale
The old OSS-Fuzz fuzz_eval.c returns immediately unless the last input byte is 0; libFuzzer inputs almost never end in NUL, so JS_Eval and the whole parser/interpreter path were never exercised. H (f0dd7af07, 2024-03-25) allocates Size+1 bytes, NUL-terminates, and evaluates all Size bytes. The defect predates M (which only fixes DataView endianness), hence introduced_by_this_change=false. Measured with gcov: under h(M^1) and h(M) JS_EvalThis/JS_Eval/JS_EvalInternal are hit 0 times; under h(fix) they are hit 5 times; the same 0-hit result holds on M^1. Silent input_format degradation.

## 证据
- H^1 fuzz_eval.c: `if (Data[Size-1] != 0) return 0;` before JS_Eval
- H f0dd7af07 replaces it with malloc(Size+1)/memcpy/NUL-terminate and JS_Eval(..., Size, ...)
- gcov on quickjs.c: JS_EvalThis (34526/34530/34535/34537), JS_Eval (34540/34543) and JS_EvalInternal dispatch (34501/34504) have 0 hits with the old harness on both lib(M^1) and lib(M), and 5 hits with the fixed harness
- Both old and fixed harness build and exit 0 on the 5 non-NUL seeds; the difference is silent coverage, not a crash

