# V3-143 — expat @ d97a123d0b48

- label: **negative** / explicit / type `configuration` / introduced_by_this_change = None
- change: https://github.com/libexpat/libexpat/commit/d97a123d0b48f6a36f3bcc1984b4c287243718fc (Stop casting void* results from calls to .malloc_fcn (#553))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['expat/fuzz/xml_parse_fuzzer.c'] (target `xml_parse_fuzzer_UTF-8`)

## 理由
本次提交（Stop casting void* results from calls to .malloc_fcn (#553)）只删除 expat/lib/xmlparse.c 中 malloc_fcn 返回值上的显式强制转换（7 个 hunk），属于 C/C++ 兼容性清理，与 V3-114/V3-140 同类归为 configuration，不改变库的行为。harness expat/fuzz/xml_parse_fuzzer.c 未改动，前后均可编译（compile_matrix 两格 ok），5772 条语料回放无新增崩溃。所选 5 个改动行中被固定语料覆盖 4 行：6550 命中 5773、6886 命中 311、6955 命中 635、7243 命中 367；xmlparse.c:6926（lookup() 哈希表扩容分支）命中 0 次，因此 patch_cov=0.8（4/5），verification 如实记录。属于显式 configuration 阴性。

## Rationale
This commit ('Stop casting void* results from calls to .malloc_fcn (#553)') only removes explicit casts on memsuite->malloc_fcn results in expat/lib/xmlparse.c (7 hunks); it is a C/C++ compatibility cleanup (configuration, consistent with V3-114/V3-140) with no semantic change. The harness expat/fuzz/xml_parse_fuzzer.c is unchanged by M; both builds compile ok and replay of 5772 corpus inputs shows no new crashes. Of the 5 selected changed lines, 4 are covered by the fixed corpus (6550=5773, 6886=311, 6955=635, 7243=367); xmlparse.c:6926 (table-rehash branch of lookup()) has 0 hits, so patch_cov=0.8 (4/5), recorded as measured. An explicit configuration negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 5772,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 0.8
}
```
