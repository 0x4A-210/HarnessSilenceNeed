# V3-37 — jansson @ c52e770a3f15

- label: **negative** / silent / type `lifecycle` / introduced_by_this_change = None
- change: https://github.com/akheron/jansson/commit/c52e770a3f153701b0b41f9d76bd478a771f23ac (Merge pull request #741 from akheron/depth-limit)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['test/ossfuzz/json_load_dump_fuzzer.cc'] (target `json_load_dump_fuzzer`)

## 理由
本次提交为序列化（src/dump.c do_dump）、比较与深拷贝（src/value.c json_equal / json_deep_copy）增加递归深度上限（JSON_PARSER_MAX_DEPTH = 2048），超限时返回错误。表面上与“新增错误通道而 harness 不读取”的隐式 lifecycle 阳性相似。但检查 json_load_dump_fuzzer.cc 可见：① 该 harness 调用的是 json_dumps()（检查 out != NULL 后 free）与 json_dump_callback()（忽略返回值），随后无条件调用 json_decref(jobj) 释放资源，并不存在未释放泄露；② harness 通过 json_loadb() 构造对象，而 parse_value() 在解析期已强制深度不超过 JSON_PARSER_MAX_DEPTH，导致经 json_loadb() 解析出的树最大深度 <= 2047，do_dump() 第 225 行超限分支在既有入口契约下结构性不可达；③ src/value.c 中的 json_equal()/json_deep_copy() 属于 harness 本来不使用的入口（D7c）。因此 harness 无需修改，属于隐式 lifecycle 阴性。

## Rationale
This commit adds a recursion-depth limit (JSON_PARSER_MAX_DEPTH = 2048) to serialisation (do_dump in src/dump.c), comparison, and deep copy (json_equal / json_deep_copy in src/value.c), returning an error beyond the limit. On the surface this matches a silent lifecycle positive (a new error channel the harness never reads). However, json_load_dump_fuzzer.cc calls json_dumps() (checking out != NULL before free()) and json_dump_callback() (ignoring its return value), and always frees jobj unconditionally via json_decref(jobj), avoiding leaks. Moreover, because json_loadb() enforces JSON_PARSER_MAX_DEPTH during parsing, any parsed json_t tree has depth <= 2047, making the depth >= 2048 bailout at do_dump line 225 unreachable through json_loadb() (explaining patch_cov = 0.042), while json_equal() and json_deep_copy() are unused entry points under D7c. No harness update needed: silent lifecycle negative.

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
 "patch_cov": 0.042,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 6193992,
    "gap_covered": [
     1,
     0
    ]
   },
   {
    "seed": 2,
    "execs": 5278504,
    "gap_covered": [
     1,
     0
    ]
   },
   {
    "seed": 3,
    "execs": 9505573,
    "gap_covered": [
     1,
     0
    ]
   }
  ]
 }
}
```
