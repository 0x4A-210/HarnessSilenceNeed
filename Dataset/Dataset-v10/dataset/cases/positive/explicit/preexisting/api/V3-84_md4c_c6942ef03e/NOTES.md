# V3-84 — md4c @ c6942ef03ed4

- label: **positive** / explicit / type `api` / introduced_by_this_change = False
- change: https://github.com/mity/md4c/commit/c6942ef03ed46a67bd9b3af8ce1eefd781622777 (Treat TABLECELLBOUNDARIES chain as special one.)
- origin: real_commit; route: fix_anchored; gt: maintainer_fix
- harness: intree ['test/fuzzers/fuzz-mdhtml.c'] (target `fuzz-mdhtml`)
- fix H: https://github.com/mity/md4c/commit/821477b1da48e021058b78b0ff08e39b2619e5f5

## 理由
本次提交 M（c6942ef0，2024-01-10，Treat TABLECELLBOUNDARIES chain as special one）只修改 src/md4c.c 的一行表格单元格边界判定，并补充 test/tables.txt 用例，正是 fuzz-mdhtml 通过 md_html() 驱动的解析路径。但 harness 自 a27f8dc（2023-12-12，编辑该文件时把 `size` 误写成 `ize`）起就无法编译：`ize -= 2 * sizeof(unsigned);` 引用未声明的标识符。因此 M^1 与 M 都编不过，退化早于本次 diff，属于非本次引入的显式 api 编译退化；维护者在 821477b1da（2024-01-10，Fix typo in fuzz-mdhtml.c, preventing oss-fuzz from working）中把 `ize` 改回 `size` 后恢复构建。修复前该 harness 完全无法工作，M 修改的库路径也不可达。

## Rationale
This commit M (c6942ef0, 2024-01-10, 'Treat TABLECELLBOUNDARIES chain as special one') changes one line of table-cell-boundary logic in src/md4c.c plus a test case, exactly the parsing path the fuzz-mdhtml target drives through md_html(). But the in-tree harness has not compiled since a27f8dc (2023-12-12), where an edit mistyped `size` as `ize`: `ize -= 2 * sizeof(unsigned);` references an undeclared identifier. Both M^1 and M therefore fail to build; the degradation predates this diff. The maintainer's fix 821477b1da (2024-01-10, 'Fix typo in fuzz-mdhtml.c, preventing oss-fuzz from working') restores `size` and the build. Before that fix the harness cannot run at all, so the library path M touches is unreachable: a pre-existing explicit api compile degradation.

## Verification summary
```json
{
 "compile_matrix": {
  "h(W0^1) x lib(W0^1)": "ok",
  "h(W0) x lib(W0)": "fail",
  "h(M^1) x lib(M^1)": "fail",
  "h(M^1) x lib(M)": "fail",
  "h(fix) x lib(M)": "ok"
 },
 "explicit_signal": "compile_failure"
}
```
