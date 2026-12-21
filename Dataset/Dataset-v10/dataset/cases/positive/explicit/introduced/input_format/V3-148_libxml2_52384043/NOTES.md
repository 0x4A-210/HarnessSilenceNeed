# V3-148 — libxml2 @ 52384043

- label: **positive** / explicit / type `input_format` / introduced_by_this_change = True
- M: `5238404325cc96644a23703ca919c78282f650ca`  (parser: Pass resource type to resource loader)
- M^1: `f96dca9c0e639b2dc358d4643cc6ccd3ccfc9b47`
- H (coupled fix = M): `5238404325cc96644a23703ca919c78282f650ca`
- source: `input/source/` = M lib + M^1 fuzz/; `change.diff` = M 的 lib hunks(排除 fuzz/)
- harness: intree `fuzz/xml.c` (target `xml`)，pinned 为 M^1 版

## 理由
本次提交 M(52384043,'parser: Pass resource type to resource loader')把公开的资源加载器回调类型 xmlResourceLoader 的第 4 个参数由 int 改为枚举 xmlResourceType(include/libxml/parser.h),并同步改了库内多处(SAX2.c/parser.c/parserInternals.c/xinclude.c 等)。这是库改变了'fuzz 字节 -> 解析器输入'的资源加载回调契约。libxml2 自带 fuzz harness(M^1,fuzz/xml.c)把旧签名(int type)的 xmlFuzzResourceLoader 传给 xmlCtxtSetResourceLoader(fuzz/xml.c:57、:98)。在 clang>=16 上 -Wincompatible-function-pointer-types 默认即为 error(数据集构建工具链为 /da4/.../hd/bin/clang = clang-18.1.3 自建),因此 h(M^1)xlib(M) 编译失败(incompatible function pointer types: 'int(...,int,...)' vs 'xmlResourceLoader' aka 'int(*)(...,xmlResourceType,...)'),不产出 xml 目标;h(M^1)xlib(M^1) 正常构建。注:在 clang<=15 上该诊断为警告、可编过——本样本的'编译失败'以数据集 clang-18 工具链为准(本地已用 clang-14 + -Werror=incompatible-function-pointer-types 复现同一 error)。M 为耦合提交,同时把 fuzz/fuzz.c/fuzz.h/genSeed.c 的回调签名改为 xmlResourceType,故 h(M)xlib(M) 恢复构建。属本次引入、经编译失败暴露的 input_format 阳性。

## Rationale
Commit M (52384043, 'parser: Pass resource type to resource loader') changes the public xmlResourceLoader callback typedef, turning its 4th parameter from int into the enum xmlResourceType (include/libxml/parser.h), and updates the library accordingly (SAX2.c/parser.c/parserInternals.c/xinclude.c etc.). This changes the library contract for the 'fuzz bytes -> parser input' resource-loader callback. libxml2's in-tree fuzz harness (M^1, fuzz/xml.c) passes the old-signature (int type) xmlFuzzResourceLoader to xmlCtxtSetResourceLoader (fuzz/xml.c:57, :98). On clang>=16, -Wincompatible-function-pointer-types is a default error (the dataset build toolchain is /da4/.../hd/bin/clang = clang-18.1.3 self-built), so h(M^1) x lib(M) fails to compile (incompatible function pointer types: 'int(...,int,...)' vs 'xmlResourceLoader' aka 'int(*)(...,xmlResourceType,...)') and the xml target is not produced, while h(M^1) x lib(M^1) builds. Note: on clang<=15 the diagnostic is only a warning (it builds); this sample's compile failure is defined against the dataset's clang-18 toolchain (reproduced locally with clang-14 -Werror=incompatible-function-pointer-types). M is a coupled commit that also updates fuzz/fuzz.c/fuzz.h/genSeed.c to the xmlResourceType signature, so h(M) x lib(M) builds again. An introduced input_format positive surfaced by a compile failure.

## 工具链说明
编译失败在 **clang>=16**（`-Wincompatible-function-pointer-types` 默认为 error）成立，数据集构建工具链为 clang-18.1.3；在 clang<=15 上为警告、可编过。本地以 clang-14 + `-Werror=incompatible-function-pointer-types` 复现同一 error（fuzz/xml.c:57、:98）。
