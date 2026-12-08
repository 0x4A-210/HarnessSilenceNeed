# V3-133 — md4c @ f895c2bbdf8f

- label: **negative** / silent / type `mix` ['input_format', 'state'] / introduced_by_this_change = None
- change: https://github.com/mity/md4c/commit/f895c2bbdf8fe6fdcd5f5b5cc9edd2e29e6342b1 (Preserve punctuation in permissive autolink URL tails)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['test/fuzzers/fuzz-mdhtml.c'] (target `fuzz-mdhtml`)

## 理由
本次提交（保留 permissive autolink URL 尾部中的标点）修改 md4c 的 src/md4c.c。改动落在 markdown 解析/渲染的常规路径上：fuzz-mdhtml 只把输入字节与固定配置交给公开入口，按既有契约消费输出，不依赖被改动的内部状态；固定种子语料回放中这些行被反复求值（见 evidence），随机 fuzz 在多个种子下同样覆盖。harness 无需修改，属于隐式阴性。

## Rationale
This commit (Preserve punctuation in permissive autolink URL tails) changes md4c's src/md4c.c. The change lies on the ordinary markdown parse/render path: fuzz-mdhtml only hands input bytes and a fixed configuration to the public entry points and consumes the output per the existing contract, without depending on the internal state that was changed; the selected lines are evaluated repeatedly on the fixed seed corpus (see evidence) and random fuzzing reaches them in multiple seeds. No harness change is needed: a silent negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 8719,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 5321410,
    "gap_covered": [
     10
    ]
   },
   {
    "seed": 2,
    "execs": 5337820,
    "gap_covered": [
     10
    ]
   },
   {
    "seed": 3,
    "execs": 5366560,
    "gap_covered": [
     10
    ]
   }
  ]
 }
}
```
