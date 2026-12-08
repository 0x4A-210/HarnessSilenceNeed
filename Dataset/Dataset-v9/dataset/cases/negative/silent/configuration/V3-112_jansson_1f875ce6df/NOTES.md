# V3-112 — jansson @ 1f875ce6df1c

- label: **negative** / silent / type `configuration` / introduced_by_this_change = None
- change: https://github.com/akheron/jansson/commit/1f875ce6df1cd345519a5c62211d1820c9cd6578 (Merge pull request #717 from WilhelmWiens/Realloc)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['test/ossfuzz/json_load_dump_fuzzer.cc'] (target `json_load_dump_fuzzer`)

## 理由
本次提交（字符串缓冲区改用 realloc 扩容（容量策略））修改 jansson 的 src/strbuffer.c。改动落在 markdown 解析/渲染的常规路径上：json_load_dump_fuzzer 只把输入字节与固定配置交给公开入口，按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式阴性。

## Rationale
This commit (stringbuffer: grow with realloc instead of allocate+memcpy+free) changes jansson's src/strbuffer.c. The change lies on the ordinary markdown parse/render path: json_load_dump_fuzzer only hands input bytes and a fixed configuration to the public entry points and consumes the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent negative.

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
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 3444735,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 4578829,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 4090790,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```
