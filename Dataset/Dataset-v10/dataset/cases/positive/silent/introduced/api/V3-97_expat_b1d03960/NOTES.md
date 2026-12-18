# V3-97 — expat @ b1d039607d3d

- label: **positive** / silent / type `api` / introduced_by_this_change = True
- change: https://github.com/libexpat/libexpat/commit/b1d039607d3d8a042bf0466bfcc1c0f104e353c8 (lib: Protect against billion laughs attacks (approach 3.0.21))
- origin: real_github; route: head_audit; gt: counterfactual_fix
- harness: intree ['expat/fuzz/xml_parse_fuzzer.c'] (target `xml_parse_fuzzer_UTF-8`)

## 理由
本次提交为 expat 新增十亿笑攻击防护，并增加两个公开 setter API：XML_SetBillionLaughsAttackProtectionMaximumAmplification()（expat/lib/xmlparse.c:2526-2536）与 XML_SetBillionLaughsAttackProtectionActivationThreshold()（xmlparse.c:2538-2546），声明在 expat/lib/expat.h:1030/1035。expat/CMakeLists.txt:91 默认 EXPAT_DTD=ON（第 224 行映射为 XML_DTD），harness 的 cmake 构建未关闭它，因此这两个函数会被编译进来；但 expat/fuzz/xml_parse_fuzzer.c 只调用 XML_ParserCreate/XML_Parse/XML_ParserFree，从未调用这两个 setter，所以函数体覆盖率为 0（gcov: 2527/2539 hits=0）。本次同时新增的 accounting/entity-tracking 逻辑在常规解析路径上执行（例如 xmlparse.c:2629、5150），并非 0 覆盖。反事实补丁在 harness 中加入两个 setter 调用后，这两处由 0 变为 200 次命中且无新崩溃。因此这是本次引入、仅由新增公开配置 API 未被 harness 调用导致的隐式 api 阳性。

## Rationale
This commit adds billion-laughs attack protection to expat, including two new public setter APIs: XML_SetBillionLaughsAttackProtectionMaximumAmplification() (expat/lib/xmlparse.c:2526-2536) and XML_SetBillionLaughsAttackProtectionActivationThreshold() (xmlparse.c:2538-2546), declared at expat/lib/expat.h:1030/1035. expat/CMakeLists.txt:91 defaults EXPAT_DTD to ON (mapped to XML_DTD at line 224) and the harness's cmake build does not disable it, so both setters are compiled in; however, expat/fuzz/xml_parse_fuzzer.c only calls XML_ParserCreate/XML_Parse/XML_ParserFree and never calls these two setters, so their bodies have 0 coverage (gcov: 2527/2539 hits = 0). The accounting/entity-tracking code added by M runs on the ordinary parse path (e.g. accountingDiffTolerated is called at xmlparse.c:2629, entityTrackingOnOpen at xmlparse.c:5150), so it is not a coverage gap. The counterfactual patch adds calls to both setters and drives these two bodies from 0 to 200 hits with no new crash. A silent api positive introduced by this change, caused solely by new public configuration APIs the harness never calls.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok",
  "h(fix) x lib(M)": "ok"
 },
 "coverage": {
  "xmlparse.c:2527": {
   "before_delta": 0,
   "after_delta": 200
  },
  "xmlparse.c:2539": {
   "before_delta": 0,
   "after_delta": 200
  }
 },
 "counterfactual_fix": "verification/counterfactual_fix.diff"
}
```
