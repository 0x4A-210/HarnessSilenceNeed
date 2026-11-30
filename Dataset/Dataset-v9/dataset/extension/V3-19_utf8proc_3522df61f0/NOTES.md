# V3-19 — utf8proc @ 3522df61f03e

- label: **positive** / silent / type `configuration` / introduced_by_this_change = True
- change: https://github.com/JuliaStrings/utf8proc/commit/3522df61f03ecb1e5787696c901b8bce23705855 (normalize_utf32: keep grapheme-break sentinels when stripping control characters (#371))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['test/fuzzer.c'] (target `utf8proc_fuzzer`)

## 理由
本次提交为 utf8proc_normalize_utf32() 在 UTF8PROC_STRIPCC 下新增了对 UTF8PROC_CHARBOUND 字素边界哨兵(-1)的处理：(1) 不再把 -1 哨兵当作控制字符剥除(新增 uc>=0 守卫)；(2) 剥除一个控制字符时，连同它前面由 CHARBOUND 放置的边界哨兵一并删除(utf8proc.c:648 的 `else if ((options & UTF8PROC_CHARBOUND) && wpos>0 && buffer[wpos-1]==-1) wpos--`)。该新语义只有在同一次调用同时置位 STRIPCC|CHARBOUND 时才触发——diff 自带的单元测试 graphemetest.c 正是用 `UTF8PROC_CHARBOUND|UTF8PROC_STRIPCC` 组合来验证它。但 fuzzer harness(test/fuzzer.c)对 normalize_utf32 的全部直接调用都只带 STRIPCC 不带 CHARBOUND(第51-65行)，带 CHARBOUND 的只有 utf8proc_map(…) 且不带 STRIPCC(第84-96行)，两者从不组合。因此 STRIPCC 分支内 (options & UTF8PROC_CHARBOUND) 恒为假，648 行的哨兵删除副作用在 harness 下永不执行。patch_cov=1.0 具误导性：那是行覆盖，648 被记为命中仅因该 else-if 条件被求值并短路，并不代表 wpos-- 新行为被触发。属本次改动引入、无崩溃/无报错的隐式 configuration 退化(选项组合缺口)。反事实修复：在 harness 增加一次 `utf8proc_normalize_utf32(copy, size, UTF8PROC_STRIPCC | UTF8PROC_CHARBOUND)`(或先经 CHARBOUND 产生哨兵再以 STRIPCC 归一)，≤10 行、只改 harness 即可覆盖 648 行。

## Rationale
This commit teaches utf8proc_normalize_utf32() under UTF8PROC_STRIPCC to handle the UTF8PROC_CHARBOUND grapheme-break sentinel (-1): (1) a -1 sentinel is no longer stripped as a control character (new uc>=0 guard); (2) when a control character is stripped, the boundary sentinel CHARBOUND placed before it is dropped too (utf8proc.c:648: `else if ((options & UTF8PROC_CHARBOUND) && wpos>0 && buffer[wpos-1]==-1) wpos--`). This new behaviour only fires when a single call sets STRIPCC and CHARBOUND together -- the diff's own unit test graphemetest.c exercises the fix precisely via UTF8PROC_CHARBOUND|UTF8PROC_STRIPCC. But the fuzz harness (test/fuzzer.c) makes every direct normalize_utf32 call with STRIPCC but never CHARBOUND (lines 51-65), and only sets CHARBOUND via utf8proc_map without STRIPCC (lines 84-96); the two are never combined. So (options & UTF8PROC_CHARBOUND) is constant false inside the STRIPCC branch and the sentinel-dropping side effect on line 648 never executes. patch_cov=1.0 is misleading: it is line coverage, and 648 is marked hit only because the else-if condition is evaluated and short-circuits, not because wpos-- runs. Silent configuration degradation (option-combination gap) introduced by this change. Counterfactual fix: add one harness call utf8proc_normalize_utf32(copy, size, UTF8PROC_STRIPCC | UTF8PROC_CHARBOUND); <=10 lines, harness only, covers line 648.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 684,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0
}
```
> 注：`patch_cov=1.0` 为**行覆盖**，不是分支/语义覆盖。utf8proc.c:648 的哨兵删除副作用 `buffer[wpos-1]==-1 → wpos--` 因 harness 从不同时置位 STRIPCC|CHARBOUND 而实际从未执行；648 被记为命中仅因其 else-if 条件被求值并短路（详见上文「理由」）。
