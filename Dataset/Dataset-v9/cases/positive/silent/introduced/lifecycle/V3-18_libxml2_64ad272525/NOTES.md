# V3-18 — libxml2 @ 64ad2725250f

- label: **positive** / silent / type `lifecycle` / introduced_by_this_change = True
- change: https://github.com/GNOME/libxml2/commit/64ad2725250f35e997c6a8df4e7d626bf7f29253 (parser: Introduce per-context resource loader)
- origin: real_commit; route: fix_anchored; gt: maintainer_fix
- harness: intree ['fuzz/xml.c'] (target `xml`)
- fix H: https://github.com/GNOME/libxml2/commit/116d8c01664e0f6f9b1b68d445a99f540c32a106

## 理由
本次提交为解析器上下文引入按上下文注册的资源加载器：新增 xmlResourceLoader 回调类型、xmlParserCtxt 的 resourceLoader / resourceCtxt 两个字段、安装函数 xmlCtxtSetResourceLoader()，并在 xmlLoadExternalEntity() 顶部加入一条分支——只要上下文装过加载器，就由它来取文档 / DTD / 外部实体，不再走全局通道；同一提交把 xmlSetExternalEntityLoader() 等全局注册接口标注为 DEPRECATED，即「在上下文创建之后注册加载器」成为新的初始化步骤。xml harness 未作修改：它只在 LLVMFuzzerInitialize() 里用 xmlSetExternalEntityLoader(xmlFuzzEntityLoader) 装全局加载器，对每次 xmlNewParserCtxt() / xmlCreatePushParserCtxt() 得到的上下文从不调用 xmlCtxtSetResourceLoader()，ctxt->resourceLoader 恒为 NULL，于是安装函数体与新的分发分支覆盖恒为 0，而 harness 照常解析、照常报错。资源加载通道的建立属于上下文生命周期中的初始化步骤，因此这是本次引入的隐式 lifecycle 退化。维护者在同一天 16:36（本次提交后 14 分钟）以 116d8c01「fuzz: Move to per-context resource loader」修正了 harness：在 fuzz/fuzz.c 中新增结构化回调 xmlFuzzResourceLoader()，在两处上下文创建之后各调用一次 xmlCtxtSetResourceLoader()，并移除 LLVMFuzzerInitialize() 里的全局 xmlSetExternalEntityLoader()；同语料下缺口行被覆盖，故本样本的真值来源为维护者修复。

## Rationale
This commit introduces a per-context resource loader for the parser: it adds the xmlResourceLoader callback type, the resourceLoader/resourceCtxt fields of xmlParserCtxt, the installer xmlCtxtSetResourceLoader(), and a branch at the top of xmlLoadExternalEntity() that, whenever a loader has been installed on the context, loads documents, DTDs and external entities through it instead of the global channel; the same commit marks xmlSetExternalEntityLoader() and the other global registration entry points as DEPRECATED, so registering the loader right after the context is created becomes the intended initialisation step. The xml harness is unchanged: it installs only the global loader with xmlSetExternalEntityLoader(xmlFuzzEntityLoader) in LLVMFuzzerInitialize() and never calls xmlCtxtSetResourceLoader() on the contexts it creates with xmlNewParserCtxt()/xmlCreatePushParserCtxt(), so ctxt->resourceLoader is always NULL and both the installer body and the new dispatch branch keep zero coverage while the harness parses and reports errors as before. Setting up the resource-loading channel is an initialisation step of the context lifecycle, so this is an introduced silent lifecycle degradation. The maintainers fixed the harness the same day at 16:36, 14 minutes after this commit, in 116d8c01 "fuzz: Move to per-context resource loader": it adds the structured callback xmlFuzzResourceLoader() to fuzz/fuzz.c, calls xmlCtxtSetResourceLoader() after each of the two context creations in fuzz/xml.c, and removes the global xmlSetExternalEntityLoader() from LLVMFuzzerInitialize(); on the same corpus the gap lines are covered, so the ground truth of this sample is the maintainer fix.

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
    "execs": 504402,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 2,
    "execs": 506253,
    "gap_covered": [
     0
    ]
   },
   {
    "seed": 3,
    "execs": 487723,
    "gap_covered": [
     0
    ]
   }
  ],
  "with_fix": [
   {
    "seed": 1,
    "execs": 518051,
    "gap_covered": [
     5
    ]
   },
   {
    "seed": 2,
    "execs": 507530,
    "gap_covered": [
     5
    ]
   }
  ]
 },
 "applies_to_parent": false
}
```
