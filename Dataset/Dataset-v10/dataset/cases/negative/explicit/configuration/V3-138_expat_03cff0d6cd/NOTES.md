# V3-138 — expat @ 03cff0d6cd68

- label: **negative** / explicit / type `configuration` / introduced_by_this_change = None
- change: https://github.com/libexpat/libexpat/commit/03cff0d6cd682f49da36919158e7811f85963858 (Update fallthrough annotations to satisfy Clang and GCC (#1224))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['expat/fuzz/xml_parse_fuzzer.c'] (target `xml_parse_fuzzer_UTF-8`)

## 理由
本次提交（Update fallthrough annotations to satisfy Clang and GCC (#1224)）修改了 expat/CMakeLists.txt, expat/ConfigureChecks.cmake, expat/lib/Makefile.am, expat/lib/fallthrough.h, expat/lib/siphash.h, expat/lib/xmlparse.c …。所选的改动行（expat/lib/xmltok_impl.c:9 行）位于该提交新增/重写的代码里，在 XML 解析 harness 的固定语料上被实际执行（预筛实测覆盖），因此这是一个可判定为「显式阴性」的改动：harness 只把输入字节交给库并消费结果，不依赖内部实现细节；库对外行为对合法输入保持一致，变更前后 harness 均可编译，固定语料回放无新增崩溃，改动行被语料覆盖。本次改动为 fallthrough 标注与 -Wimplicit-fallthrough 编译告警选项，属于编译宏/编译选项层面的 configuration 变化，不影响输入格式；harness 无需修改，属于显式 configuration 阴性。

## Rationale
This commit (Update fallthrough annotations to satisfy Clang and GCC (#1224)) changes expat/CMakeLists.txt, expat/ConfigureChecks.cmake, expat/lib/Makefile.am, expat/lib/fallthrough.h, expat/lib/siphash.h, expat/lib/xmlparse.c …. The selected changed lines (expat/lib/xmltok_impl.c:9 lines) are part of the code the commit adds/rewrites and are actually executed by the harness's fixed corpus (measured during pre-screening), so the change is decidable as an explicit negative: the harness only hands input bytes to the library and consumes its result, not depending on internal implementation details; library behaviour for valid input is unchanged, the harness compiles before and after, fixed-corpus replay shows no new crash, and the changed lines are covered. The change adds fallthrough annotations and a -Wimplicit-fallthrough compiler warning option, a compile-macro/compile-option (configuration) change with no input-format change. No harness change is needed: an explicit configuration negative.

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