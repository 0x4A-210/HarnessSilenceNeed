# V3-164 — cairo @ 1adaf1e7c58f

- label: **positive** / silent / type `lifecycle` / introduced_by_this_change = False
- M: `1adaf1e7c58f062481e635feba0cb1308f9c6a01`  (recording surface: Implement finish via reset)
- M^1: `4fb80a9aef5176a6653c865492e4a05142e0000e`
- H: `e946b5e412fd0be65c0cc191186c00304349935b` (OSS-Fuzz harness fix)
- H^1: `0aa33e1ea89b5b4cb158123917ca506a09fac978` (old harness revision)
- source: `input/source/` = 4935 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/cairo/targets/raster_fuzzer.c`, `projects/cairo/build.sh` (target `raster_fuzzer`)

## 理由
OSS-Fuzz 旧 raster_fuzzer.c 用 cairo_raster_source_pattern_set_acquire() 注册了 acquire/release 回调，但随后对同一个普通 surface 调用 cairo_pdf_surface_set_page_label()/set_metadata()。这两个函数只对 PDF surface 有效，会把 surface 置入错误态，cairo_paint() 不再正常派发 raster-source 的 acquire/release 生命周期回调。H（e946b5e41，2026-03-22，'remove PDF API calls that prevent acquire callback'）删除这两行。缺陷是 harness 的调用顺序/生命周期用法错误，与库 M 无关，M^1 上同样存在，故 introduced=false。属于隐式 lifecycle 退化。

## Rationale
The old OSS-Fuzz raster_fuzzer.c registers acquire/release callbacks via cairo_raster_source_pattern_set_acquire(), then calls cairo_pdf_surface_set_page_label()/set_metadata() on the ordinary target surface. Those PDF-only calls put the surface into an error state before cairo_paint(), so the raster-source acquire/release lifecycle callbacks are not dispatched. H (e946b5e41, 2026-03-22, 'remove PDF API calls that prevent acquire callback') deletes the two calls. Harness-side lifecycle/call-order misuse, independent of M and present at M^1, hence introduced=false. Silent lifecycle degradation.

## 证据
- H^1 raster_fuzzer.c includes <cairo-pdf.h> and calls cairo_pdf_surface_set_page_label(surface, buf) and cairo_pdf_surface_set_metadata(surface, ...) before cairo_paint()
- H e946b5e41 removes both calls and the cairo-pdf.h include
- H diff is harness-only; the same calls exist at M^1

