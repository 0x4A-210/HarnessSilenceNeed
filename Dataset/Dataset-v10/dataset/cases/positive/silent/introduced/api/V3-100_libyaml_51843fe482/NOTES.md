# V3-100 — libyaml @ 51843fe48257

- label: **positive** / silent / type `api` / introduced_by_this_change = True
- change: https://github.com/yaml/libyaml/commit/51843fe48257c6b7b6e70cdec1db634f64a40818 (Limit depth of nesting by default)
- origin: real_commit; route: forward_scan; gt: static_analysis
- harness: oss ['projects/libyaml/libyaml_parser_fuzzer.c'] (target `libyaml_parser_fuzzer`)

## 理由
本次提交新增导出 API yaml_set_max_nest_level(int max)：声明在 include/yaml.h:1471，定义在 src/parser.c:171-175（设置 MAX_NESTING_LEVEL）。oss-fuzz 的 projects/libyaml/libyaml_parser_fuzzer.c 只调用 yaml_parser_initialize / yaml_parser_set_input_string / yaml_parser_parse / yaml_parser_delete（第 32-46 行），从未调用 yaml_set_max_nest_level，因此该 setter 函数体覆盖率为 0。编译与回放均正常（前后两格编译 ok，2691 条语料回放 0 崩溃）；已记录的 patch_cov=1.0 只统计了 14 条未改动的 parser 行，不含新 API。仅做静态分析、未跑反事实：M 新增公开 API 且 harness 未调用 —— 本次引入的隐式 api 阳性。

## Rationale
This commit adds the exported API yaml_set_max_nest_level(int max) — declared at include/yaml.h:1471 and defined at src/parser.c:171-175 (sets MAX_NESTING_LEVEL). The oss-fuzz harness projects/libyaml/libyaml_parser_fuzzer.c only calls yaml_parser_initialize / yaml_parser_set_input_string / yaml_parser_parse / yaml_parser_delete (lines 32-46) and never calls yaml_set_max_nest_level (grep 0), so the new setter body has 0 coverage. The build and replay are clean (both compile ok; 0 crashes on a 2691-input corpus). The recorded patch coverage (14 pre-existing parser lines, patch_cov 1.0) does not include the new API. Static analysis only (counterfactual not run): a new public API added by M that the harness never calls — silent api positive introduced by this change.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 2691,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "static_analysis": {
  "gap": "src/parser.c:171-175",
  "counterfactual_coverage": "not_run"
 }
}
```
