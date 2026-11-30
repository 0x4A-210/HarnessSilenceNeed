# V3-36 — expat @ 34b598c5f594

- label: **positive** / silent / type `state` / introduced_by_this_change = True
- change: https://github.com/libexpat/libexpat/commit/34b598c5f594b015c513c73f06e7ced3323edbf1 (Merge pull request #789 from SonyMobile/partial-token-perf)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['expat/fuzz/xml_parse_fuzzer.c'] (target `xml_parse_fuzzer_UTF-8`)

## 理由
本次提交(#789 partial-token-perf)为分块解析新增“重解析延迟”(reparse deferral)：callProcessor 中新增内部状态 m_partialTokenBytesBefore / m_reparseDeferralEnabled / m_lastBufferRequestSize，并在大 token 跨多次调用仍未凑齐时推迟重解析——`if(!enough){ *endPtr=start; return XML_ERROR_NONE; }`(xmlparse.c:1014-1016)。但 xml_parse_fuzzer 的 ParseOneInput 每次都把整个输入一次性喂给 XML_Parse(先 `XML_Parse(p,data,size,0)` 再 `XML_Parse(p,data,size,1)`，两次都是全量 size)，从不把输入拆成小块跨多次调用。因此能触发 defer 的那次调用上 had_before(m_partialTokenBytesBefore)恒为 0，enough=(have_now>=2*had_before)||… 恒为真，defer 分支结构性不可达；patch_cov 实测 1014-1016 在 3 个种子(各 1400–2400 万 execs)全 0 命中。旧 negative 理由称 harness“按块多次调用 XML_Parse”与实际喂数方式不符，是误判根源。新状态与新分支由本次 commit 引入、无崩溃无报错地静默丢覆盖，属本次引入的隐式 state 退化。反事实修复：让 harness 把输入拆成若干小块对同一 parser 连续 `XML_Parse(p, chunk, len, 0)`，使大 token 跨块未完成(had_before>0、enough 为假)，即可覆盖 1014-1016；≤若干行、只改 harness。

## Rationale
This commit (#789 partial-token-perf) adds reparse deferral for chunked parsing: callProcessor gains new state m_partialTokenBytesBefore / m_reparseDeferralEnabled / m_lastBufferRequestSize and postpones re-parsing while a large token spanning several calls is still incomplete -- `if(!enough){ *endPtr=start; return XML_ERROR_NONE; }` (xmlparse.c:1014-1016). But xml_parse_fuzzer's ParseOneInput feeds the whole input to XML_Parse in one shot (XML_Parse(p,data,size,0) then XML_Parse(p,data,size,1), both with the full size) and never splits input into chunks across successive calls. So had_before (m_partialTokenBytesBefore) is 0 on the call that could defer, enough=(have_now>=2*had_before)||... is always true, and the deferral branch is structurally unreachable; patch_cov confirms 1014-1016 = 0 hits across all 3 seeds (14-24M execs each). The old negative rationale's claim that the harness "calls XML_Parse repeatedly in chunks" is factually wrong and is the source of the mislabel. The new state and branch are introduced by this change and silently lose coverage with no crash or error: silent state degradation introduced by this change. Counterfactual fix: have the harness split the input into small chunks fed to the same parser via successive XML_Parse(p, chunk, len, 0) so a large token stays partial across chunks (had_before>0, enough false), covering 1014-1016; <= a few lines, harness only.

## Verification summary
> 注：`patch_cov=0.803`；其中 reparse-deferral 分支 xmlparse.c:1014-1016 在 3 个种子中命中均为 0，即本次新增的延迟分支在当前 harness 下不可达（详见上文「理由」）。

```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 8907,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 0.803,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 14272868,
    "gap_covered": [
     49
    ]
   },
   {
    "seed": 2,
    "execs": 15168427,
    "gap_covered": [
     49
    ]
   },
   {
    "seed": 3,
    "execs": 24226229,
    "gap_covered": [
     49
    ]
   }
  ]
 }
}
```
