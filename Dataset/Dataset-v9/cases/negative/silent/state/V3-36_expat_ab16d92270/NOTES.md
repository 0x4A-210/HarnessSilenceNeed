# V3-36 — expat @ ab16d9227048

- label: **negative** / silent / type `state` / introduced_by_this_change = None
- change: https://github.com/libexpat/libexpat/commit/ab16d922704877438cb4d019745997fbfa8f9997 (Merge pull request #1506 from libexpat/eventptr-error-case)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['expat/fuzz/xml_parse_fuzzer.c'] (target `xml_parse_fuzzer_UTF-8`)

## 理由
本次提交改写 XML_Parse64() 在「首次解析即失败」这条无缓冲快路径上的错误善后逻辑：此前只做 m_eventEndPtr = m_eventPtr，于是 m_eventPtr 继续指向调用方传入的 s 缓冲区；现在解析器判断 m_eventPtr 是否落在 [s, s+len] 内，若是则先用 XmlUpdatePosition 把行列位置推进到该点、必要时通过 internalGetBuffer64() 现场申请一块内部缓冲，再把 m_eventPtr / m_eventEndPtr / m_positionPtr / m_parseEndPtr 一并重指向解析器自己的缓冲，并按 rewindBy 回退 m_parseEndByteIndex；不在区间内则把这几个指针清空。这些都是解析器跨调用维护的内部状态与其所有权约定发生变化，看上去像「库改了内部状态契约、直接驱动解析器的 harness 可能失配」。但 xml_parse_fuzzer 只做 XML_ParserCreate → 一次 XML_Parse(..., XML_TRUE) → XML_ParserFree，既不读 XML_GetCurrentByteIndex/XML_GetCurrentLineNumber，也不在出错后复用 parser 或再次喂数据，对 m_eventPtr 的新归属毫无依赖；改动行被定额 fuzz 的多个种子执行（几乎任何非法输入都会走到这条首解析失败路径），ASan 回放无新崩溃。harness 无需修改，属于隐式 state 阴性。

## Rationale
This commit rewrites what XML_Parse64() does after an error on the initial, unbuffered fast parse path. Previously it only did m_eventEndPtr = m_eventPtr, leaving m_eventPtr pointing into the caller's buffer s; now the parser checks whether m_eventPtr lies within [s, s+len] and, if so, advances the line/column position with XmlUpdatePosition, allocates an internal buffer on the spot through internalGetBuffer64() when none exists, repoints m_eventPtr / m_eventEndPtr / m_positionPtr / m_parseEndPtr into the parser's own buffer and rewinds m_parseEndByteIndex by rewindBy; otherwise it clears those pointers. This changes internal parser state maintained across calls and its ownership contract, so it looks like 'the library changed an internal state contract and a harness driving the parser directly may now mismatch'. But xml_parse_fuzzer only does XML_ParserCreate, one XML_Parse(..., XML_TRUE) and XML_ParserFree: it never reads XML_GetCurrentByteIndex/XML_GetCurrentLineNumber, never reuses the parser after an error and never feeds more data, so it does not depend on where m_eventPtr now points. The changed lines are executed in several seeds of the budgeted campaign (almost any malformed input takes this initial-parse failure path) and ASan replay shows no new crash. No harness change is needed: a silent state negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 8565,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 0.792,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 14713174,
    "gap_covered": [
     19
    ]
   },
   {
    "seed": 2,
    "execs": 14041832,
    "gap_covered": [
     19
    ]
   },
   {
    "seed": 3,
    "execs": 14495586,
    "gap_covered": [
     19
    ]
   }
  ]
 }
}
```
