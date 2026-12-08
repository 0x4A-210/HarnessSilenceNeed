# V3-187 — cjson @ 6d9f2443ab07

- label: **positive** / silent / type `lifecycle` / introduced_by_this_change = False
- change: https://github.com/DaveGamble/cJSON/commit/6d9f2443ab071f86e5d9b43025a40929ec41c46c (Fix: heap-use-after-free in merge_patch when patch is subtree of target (#1065))
- origin: real_commit; route: head_audit; gt: counterfactual_fix
- harness: intree ['fuzzing/cjson_read_fuzzer.c'] (target `cjson_read_fuzzer`)

## 理由
cJSON_Duplicate() 是 cJSON 既有的公开深拷贝生命周期接口:公开壳位于 cJSON.c:2786(调用 cJSON_Duplicate_rec),其内部递归入口在 2807 分配新节点(newitem = cJSON_New_Item(&global_hooks))。该接口早于本次 M(HEAD 提交不改动 duplicate 路径),故缺口为既有(preexisting)。OSS-Fuzz 的 cjson_read_fuzzer.c 做 ParseWithOpts/Print*/Minify/Delete,却从不调用 cJSON_Duplicate,因此这两行在 fuzz 下覆盖率恒为 0,属 lifecycle 维度缺口。反事实补丁 delta_h 在解析成功后调用一次 cJSON_Duplicate(json, 1)(recurse=true)并释放副本;公开壳 2786 与递归入口分配行 2807 随之执行(由 0 变为被覆盖),不改变解析/打印输出、不崩溃。属隐式 lifecycle 阳性,锚定自写反事实修复。

## Rationale
cJSON_Duplicate() is a long-standing public deep-copy lifecycle API: the public shell is cJSON.c:2786 (calls cJSON_Duplicate_rec), whose recursive entry allocates a new node at 2807 (newitem = cJSON_New_Item(&global_hooks)). The API predates M (the HEAD commit does not alter the duplicate path), so the gap is preexisting. The OSS-Fuzz cjson_read_fuzzer.c does ParseWithOpts/Print*/Minify/Delete but never calls cJSON_Duplicate, so these two lines have zero coverage under fuzzing: a lifecycle-dimension hole. The counterfactual delta_h, after a successful parse, calls cJSON_Duplicate(json, 1) once (recurse=true) and frees the copy; the shell line 2786 and the rec entry allocation 2807 then execute (0 -> covered) with no change to the parse/print output and no crash. A silent lifecycle positive anchored on an authored counterfactual fix.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok",
  "h(fix) x lib(M)": "ok"
 },
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 12871336,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 2,
    "execs": 11798952,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": 26680638,
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": 19239499,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 33015452,
    "gap_covered": [
     1
    ]
   }
  ]
 },
 "fuzz_Mparent_replay": {
  "without_fix": [
   {
    "seed": 1,
    "execs": "n/a (replay)",
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 2,
    "execs": "n/a (replay)",
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": "n/a (replay)",
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": "n/a (replay)",
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": "n/a (replay)",
    "gap_covered": [
     1
    ]
   }
  ]
 },
 "applies_to_parent": true
}
```
