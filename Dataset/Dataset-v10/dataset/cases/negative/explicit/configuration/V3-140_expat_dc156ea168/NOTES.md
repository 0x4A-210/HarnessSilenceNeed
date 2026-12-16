# V3-140 — expat @ dc156ea1685f

- label: **negative** / explicit / type `configuration` / introduced_by_this_change = None
- change: https://github.com/libexpat/libexpat/commit/dc156ea1685f8c162f9798c5d8c1e32d23d2ab2f ([style] Added parentheses around macro arguments (#601))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['expat/fuzz/xml_parse_fuzzer.c'] (target `xml_parse_fuzzer_UTF-8`)

## 理由
本次提交（[style] Added parentheses around macro arguments (#601)）修改了 expat/lib/xmltok.c, expat/lib/xmltok_impl.c。所选的改动行（expat/lib/xmltok.c:3 行）位于该提交新增/重写的代码里，在 XML 解析 harness 的固定语料上被实际执行（预筛实测覆盖），因此这是一个可判定为「显式阴性」的改动：harness 只把输入字节交给库并消费结果，不依赖内部实现细节；库对外行为对合法输入保持一致，变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被语料覆盖。本次改动只是给编码匹配宏定义中的参数加括号，属于编译宏层面的等价清理；harness 无需修改，属于显式 configuration 阴性。

## Rationale
This commit ([style] Added parentheses around macro arguments (#601)) changes expat/lib/xmltok.c, expat/lib/xmltok_impl.c. The selected changed lines (expat/lib/xmltok.c:3 lines) are part of the code the commit adds/rewrites and are actually executed by the harness's fixed corpus (measured during pre-screening), so the change is decidable as an explicit negative: the harness only hands input bytes to the library and consumes its result, not depending on internal implementation details; library behaviour for valid input is unchanged, the harness compiles before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. The change only parenthesises macro arguments in the encoding match macros, an equivalent cleanup at the compile-macro level (configuration). No harness change is needed: an explicit configuration negative.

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
 "patch_cov": 1.0
}
```