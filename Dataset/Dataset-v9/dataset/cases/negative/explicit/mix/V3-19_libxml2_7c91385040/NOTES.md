# V3-19 — libxml2 @ 7c91385040ff

- label: **negative** / explicit / type `mix` ['api', 'lifecycle'] / introduced_by_this_change = None
- change: https://github.com/GNOME/libxml2/commit/7c91385040ffab197f92135f7240e4d86b8f0cbb (parser: Remove unnecessary dict checks when freeing strings)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xml.c'] (target `xml`)

## 理由
本次提交同时动了公开结构体的类型和这些字符串的所有权约定。api 维度：xmlParserCtxt 的 version / encoding、xmlDoc 的 version / encoding / URL、xmlDtd 的 ExternalID / SystemID、xmlID 的 value 这些公开成员，类型从 const xmlChar * 改成 xmlChar *，公开头文件 libxml/parser.h、libxml/tree.h 随之变化，而 harness 正是通过这两个头文件使用解析器上下文和文档对象。lifecycle 维度：原来这些字段用 DICT_FREE 宏释放——先问 xmlDictOwns() 判断字符串是否属于当前作用域的 dict，不属于才 xmlFree；提交删掉 DICT_FREE，在 xmlFreeDtd()、xmlFreeDoc()、xmlCtxtReset() 等销毁路径上改成无条件 xmlFree，等于把「这些字符串永远由结构体自己拥有」确立为新的所有权/销毁约定。两个维度都在 harness 路径上：harness 每轮都 xmlNewParserCtxt → xmlCtxtReadMemory → xmlFreeDoc → xmlFreeParserCtxt，销毁路径对每个输入都执行，且 docUrl 非空、带 XML 声明和 DTD 的语料很常见。但 harness 无需任何修改：它只读 ctxt->errNo / ctxt->myDoc，从不把这些成员赋给 const xmlChar * 变量，也不自行释放它们，所以 const 去掉后照样编译，所有权收紧后也不会双重释放；改动行被固定语料覆盖，ASan 回放前后崩溃集合一致。属于显式 mix 阴性。

## Rationale
This commit changes both the types of public struct members and the ownership contract of the strings they hold. On the api side, the public members xmlParserCtxt.version/encoding, xmlDoc.version/encoding/URL, xmlDtd.ExternalID/SystemID and xmlID.value change from const xmlChar * to xmlChar *, which changes the public headers libxml/parser.h and libxml/tree.h - exactly the headers through which the harness uses the parser context and the document. On the lifecycle side, those fields used to be released through the DICT_FREE macro, which first asked xmlDictOwns() whether the string belonged to the dictionary in scope and only then called xmlFree; the commit deletes DICT_FREE and frees them unconditionally in the teardown paths xmlFreeDtd(), xmlFreeDoc() and xmlCtxtReset(), establishing 'these strings are always owned by the struct' as the new ownership and destruction contract. Both dimensions are on the harness path: every round the harness does xmlNewParserCtxt, xmlCtxtReadMemory, xmlFreeDoc and xmlFreeParserCtxt, so the teardown path runs for every input, docUrl is never NULL and corpus documents with an XML declaration or a DTD are common. Yet the harness needs no change: it only reads ctxt->errNo and ctxt->myDoc, never binds those members to a const xmlChar * variable and never frees them itself, so it still compiles after const is dropped and cannot double free after ownership is tightened. The changed lines are covered by the fixed corpus and ASan replay shows the same crash set before and after. An explicit mix negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 366,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
