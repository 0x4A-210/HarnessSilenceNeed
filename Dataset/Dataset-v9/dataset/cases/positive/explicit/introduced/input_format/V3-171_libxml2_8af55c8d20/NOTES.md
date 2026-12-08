# V3-171 — libxml2 @ 8af55c8d2071

- label: **positive** / explicit / type `input_format` / introduced_by_this_change = True
- change: https://github.com/GNOME/libxml2/commit/8af55c8d207134689b9f99ece45a8cdd525f7c4f (parser: Rename new input API functions)
- origin: real_commit_lib_hunks_only; route: coupled_scan; gt: oss_fuzz_fix
- harness: intree ['fuzz/fuzz.c', 'fuzz/fuzz.h', 'fuzz/genSeed.c'] (target `xml`)
- fix H: https://github.com/GNOME/libxml2/commit/8af55c8d207134689b9f99ece45a8cdd525f7c4f

## 理由
本次提交（libxml2 M 8af55c8d，2024-07-06，'parser: Rename new input API functions'）把『用内存/URL 构造解析器输入』这组新 API 改名，并把声明从 include/libxml/parserInternals.h 移到公开的 include/libxml/parser.h：xmlInputCreateMemory(url, mem, size, flags) → xmlNewInputFromMemory(url, mem, size, flags)，xmlInputCreateUrl/String/Fd/IO 同理改为 xmlNewInputFrom*。这是库改变了『fuzz 字节 → 解析器输入』的构造入口：fuzz harness 的 xmlFuzzResourceLoader 正是用这个构造器把 fuzz 提供的实体字节变成 parser input（fuzz/fuzz.c 中 `input = xmlInputCreateMemory(URL, entity->data, entity->size, XML_INPUT_BUF_STATIC | XML_INPUT_BUF_ZERO_TERMINATED)`），旧名字在 M 处已不存在，故 h(M^1) x lib(M) 链接失败（undefined reference to xmlInputCreateMemory；实测还表现为 xmlFuzzResourceLoader 声明与实际定义签名冲突导致 fuzz.o 编不过）。M 是耦合提交，同时把 fuzz/fuzz.c、fuzz/fuzz.h、fuzz/genSeed.c 改到新名字，所以 h(M) x lib(M) 恢复构建。实测编译+链接矩阵：h(M^1)xlib(M^1)=ok、h(M^1)xlib(M)=fail（xml 目标未产出）、h(M)xlib(M)=ok。属于本次引入、由库更换『fuzz 字节→解析器输入』构造入口 API 而导致旧 harness 无法构建的显式 input_format 阳性。

## Rationale
This commit (libxml2 M 8af55c8d, 2024-07-06, 'parser: Rename new input API functions') renames the new in-memory/URL parser-input constructors and moves their declarations from include/libxml/parserInternals.h into the public include/libxml/parser.h: xmlInputCreateMemory(url, mem, size, flags) becomes xmlNewInputFromMemory(url, mem, size, flags), with xmlInputCreateUrl/String/Fd/IO renamed to xmlNewInputFrom* likewise. The library thus changed the entry through which fuzz bytes become parser input: the harness's xmlFuzzResourceLoader builds every parser input from the fuzz-provided entity bytes with exactly this constructor (`input = xmlInputCreateMemory(URL, entity->data, entity->size, XML_INPUT_BUF_STATIC | XML_INPUT_BUF_ZERO_TERMINATED)` in fuzz/fuzz.c). The old symbols no longer exist at M, so h(M^1) x lib(M) fails to link (undefined reference to xmlInputCreateMemory; measured also as a conflicting-types error for xmlFuzzResourceLoader because the harness header was updated too). M is a coupled commit that also updates fuzz/fuzz.c, fuzz/fuzz.h and fuzz/genSeed.c to the new names, so h(M) x lib(M) builds. Measured compile+link matrix: h(M^1)xlib(M^1)=ok, h(M^1)xlib(M)=fail (xml target not produced), h(M)xlib(M)=ok. An explicit input_format positive introduced by M, caused by the library changing the fuzz-bytes-to-parser-input construction entry API.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "fail",
  "h(fix) x lib(M)": "ok"
 },
 "explicit_signal": "compile_failure"
}
```
