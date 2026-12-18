# V3-112 — jansson @ 1f875ce6df1c

- label: **positive** / silent / type `api` / introduced_by_this_change = True
- change: https://github.com/akheron/jansson/commit/1f875ce6df1cd345519a5c62211d1820c9cd6578 (Merge pull request #717 from WilhelmWiens/Realloc)
- origin: real_commit; route: forward_scan; gt: static_analysis
- harness: intree ['test/ossfuzz/json_load_dump_fuzzer.cc'] (target `json_load_dump_fuzzer`)

## 理由
本次提交（Merge PR #717, realloc）新增公开分配器 API json_set_alloc_funcs2()/json_get_alloc_funcs2() 及类型 json_realloc_t（声明 src/jansson.h:405,411,413；定义 src/memory.c:84-89、97-105）。in-tree harness test/ossfuzz/json_load_dump_fuzzer.cc 共 132 行，从未调用这两个函数，因此两个新 API 函数体覆盖率为 0。M 不改 harness；编译前后 ok，108 条种子语料回放 0→0 崩溃。verification 中 patch_cov_replay 命中的是 src/strbuffer.c:73（固定语料 2 次；fuzz 三种子 1198/1429/2126 次），对应本次提交的 strbuffer realloc 重构，不是新 API。仅做静态分析、未跑反事实：M 新增公开 API 且 harness 未调用 —— 本次引入的隐式 api 阳性。

## Rationale
This commit (Merge PR #717, realloc) adds the public allocation API json_set_alloc_funcs2()/json_get_alloc_funcs2() and json_realloc_t (src/jansson.h:405,411,413; definitions src/memory.c:84-89, 97-105). The in-tree harness test/ossfuzz/json_load_dump_fuzzer.cc (132 lines, untouched by M) never calls json_set_alloc_funcs2/json_get_alloc_funcs2 (grep 0), so both new API bodies have 0 coverage. compile_matrix ok before/after; replay of the 108-input seed corpus shows 0->0 crashes. The recorded patch coverage (patch_cov_replay hits: src/strbuffer.c:73 = 2; fuzz seeds 1198/1429/2126) is for the strbuffer realloc refactor, not the new APIs. Static analysis only (counterfactual not run): a new public API never called by the harness => silent api positive introduced by this change.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 108,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "static_analysis": {
  "gap": "src/memory.c:84-89; src/memory.c:97-105",
  "counterfactual_coverage": "not_run"
 }
}
```
