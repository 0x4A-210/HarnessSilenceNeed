# V3-71 — libxml2 @ c8eaf2236ff1

- label: **negative** / explicit / type `configuration` / introduced_by_this_change = None
- change: https://github.com/GNOME/libxml2/commit/c8eaf2236ff16667970f96f3f01e119c99d38ab2 (parser: fix division-by-zero when maxAmpl is set to 0)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xml.c'] (target `xml`)

## 理由
本次提交修复当放大上限 maxAmpl 被设为 0 时的除零/逻辑问题：xmlParserEntityCheck() 现在先判 ctxt->maxAmpl > 0 再比较展开大小，xmlCtxtSetMaxAmplification() 在 maxAmpl==0 时直接返回（0 表示用默认、不启用自定义上限）。maxAmpl 是解析器的放大保护配置项。xmlParserEntityCheck 在解析内容/实体引用时被调用，xml harness 解析语料时会走到该判定。表面上像是『库改了解析器对配置上限的处理、直接驱动它的 harness 可能失配』的 configuration 退化。但默认 maxAmpl 为 0、解析行为对合法输入不变（只是修了 0 这个边角取值），xml harness 从不设置 maxAmpl、也不依赖该配置；变更前后均可编译，固定语料回放无新崩溃，新增的 maxAmpl>0 判定行被语料执行到。harness 无需修改，属于显式 configuration 阴性。

## Rationale
This commit fixes a division-by-zero/logic issue when the amplification limit maxAmpl is set to 0: xmlParserEntityCheck() now checks ctxt->maxAmpl > 0 before comparing the expanded size, and xmlCtxtSetMaxAmplification() returns early when maxAmpl==0 (0 means use the default, do not enable a custom limit). maxAmpl is the parser's amplification-protection configuration knob. xmlParserEntityCheck is called while parsing content/entity references, which the xml harness reaches on its corpus. On the surface it looks like a configuration degradation where the library changed how the parser handles a configuration limit and a harness driving it might mismatch. But the default maxAmpl is 0 and parse behaviour for valid input is unchanged (only the corner value 0 is fixed); the xml harness never sets maxAmpl and does not depend on this configuration; it builds before and after, fixed-corpus replay shows no new crash, and the new maxAmpl>0 guard line is executed by the corpus. No harness change is needed: an explicit configuration negative.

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
