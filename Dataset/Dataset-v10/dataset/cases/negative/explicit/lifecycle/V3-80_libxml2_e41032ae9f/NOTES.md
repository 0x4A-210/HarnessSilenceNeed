# V3-80 — libxml2 @ e41032ae9f94

- label: **negative** / explicit / type `lifecycle` / introduced_by_this_change = None
- change: https://github.com/GNOME/libxml2/commit/e41032ae9f94d0db2d1074eb68ac7d69bd9e0992 (fix: add overflow checks to xmlDictAddQString in dict.c)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xml.c'] (target `xml`)

## 理由
本次提交给 xmlDictAddQString()（把『前缀:本地名』这类限定名存入字符串字典池）的字符串池按指数增长时加上溢出检查：增长 size *= 4 之前先判 size < (SIZE_MAX - sizeof(xmlDictStrings)) / 4，避免乘法回绕，必要时回退到刚好够用的大小。字符串字典池在解析带命名空间/限定名的 XML 时用来 intern 名字，池满需要新池时会走该分配/增长路径，xml harness 解析语料里常见的命名空间元素/属性时会触及。表面上像是『库改了被调用字典 API 的内存分配/增长生命周期、直接驱动它的 harness 可能失配』的 lifecycle 退化。但对外 intern 行为与返回不变（合法输入下结果一致，只是增长更安全），xml harness 只把字节交给 libxml2 解析、消费结果，不依赖字典池的增长策略；变更前后均可编译，固定语料回放无新崩溃，加了溢出检查的增长行被语料执行到。harness 无需修改，属于显式 lifecycle 阴性。

## Rationale
This commit adds an overflow check to the exponential growth of the string pool in xmlDictAddQString() (which stores qualified names like prefix:local into the string dictionary pool): before growing with size *= 4 it checks size < (SIZE_MAX - sizeof(xmlDictStrings)) / 4 to avoid a multiplication wraparound, falling back to just-enough size when needed. The string dictionary pool interns names while parsing XML with namespaces/qualified names, and the alloc/growth path runs when a pool fills and a new one is needed, which the xml harness reaches on the namespaced elements/attributes common in its corpus. On the surface it looks like a lifecycle degradation where the library changed the memory alloc/growth lifecycle of a called dictionary API and a harness driving it might mismatch. But the external intern behaviour and return are unchanged (identical results on valid input, growth is just safer), and the xml harness only hands bytes to libxml2 and consumes the result, not depending on the pool growth strategy; it builds before and after, fixed-corpus replay shows no new crash, and the overflow-checked growth lines are executed by the corpus. No harness change is needed: an explicit lifecycle negative.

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
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 534565,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 2,
    "execs": 499714,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 3,
    "execs": 664325,
    "gap_covered": [
     2
    ]
   }
  ]
 }
}
```
