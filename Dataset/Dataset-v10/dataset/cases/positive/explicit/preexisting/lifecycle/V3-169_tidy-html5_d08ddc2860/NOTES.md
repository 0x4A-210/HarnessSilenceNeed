# V3-169 — tidy-html5 @ d08ddc2860aa

- label: **positive** / explicit / type `lifecycle` / introduced_by_this_change = False
- M: `d08ddc2860aa95ba8e301343a30837f157977cba`  (Bump version. No binary change, but does affect environment.)
- M^1: `d3455575ad8f181587d2f97fde1b66ae0e7b31c9`
- H: `39580d0b77932aa878af38fd896dfc15adbb9c56` (OSS-Fuzz harness fix)
- H^1: `825dbe74f7f79644b335de4099186f62baadf9a1` (old harness revision)
- source: `input/source/` = 1607 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/tidy-html5/tidy_parse_file_fuzzer.c`, `projects/tidy-html5/build.sh` (target `tidy_parse_file_fuzzer`)

## 理由
OSS-Fuzz 旧 tidy_parse_file_fuzzer.c 里 `TidyDoc tdoc = tidyCreate(); ... if (!fp) { return 0; }` 没有 tidyRelease(tdoc)，每次 fopen 失败（例如临时文件名冲突/磁盘限制）都泄漏一个文档；同时它只 tidyParseFile 就 tidyRelease，跳过 CleanAndRepair/Diagnostics/ForceOutput/SaveBuffer。H（39580d0b7，2026-04-04，'resource leak, missing cleanup/output steps'）在错误路径补 tidyRelease 并补齐清理/输出步骤。该缺陷是 harness 自身的资源生命周期错误，与库 M 无关，M^1 上同样存在，故 introduced=false。属于显式 lifecycle（泄漏由 ASan/LSan 直接报错）。

## Rationale
The old OSS-Fuzz tidy_parse_file_fuzzer.c does `TidyDoc tdoc = tidyCreate(); ... if (!fp) { return 0; }` without tidyRelease(tdoc), leaking a TidyDoc on every fopen failure; it also skips tidyCleanAndRepair/tidyRunDiagnostics/tidySaveBuffer. H (39580d0b7, 2026-04-04, 'resource leak, missing cleanup/output steps') releases tdoc on the error path and adds the missing steps. Harness-side lifecycle defect, independent of M and present at M^1, hence introduced=false. Explicit lifecycle degradation (leak reported by ASan/LSan).

## 证据
- H^1 error path: `FILE *fp = fopen(...); if (!fp) { return 0; }` after tidyCreate() with no tidyRelease(tdoc)
- H 39580d0b7 adds `tidyRelease( tdoc );` on that path and tidyCleanAndRepair/tidyRunDiagnostics/TidyForceOutput/tidySaveBuffer
- H diff is harness-only (projects/tidy-html5)

