# V3-160 — cairo @ 4c1987b0f090

- label: **positive** / silent / type `lifecycle` / introduced_by_this_change = True
- M: `4c1987b0f090586f8c7fa5b4ceaf4f9b0bf66999`  (Fix font options leak in cairo-surface.c)
- M^1: `7bf743a92fb10a18473accd5ae3c9005debed1c5`
- H^1: `bd4572dda910747547fffbc3c4325c3f62432cea` (old harness revision)
- source: `input/source/` = 4924 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/cairo/targets/raster_fuzzer.c`, `projects/cairo/build.sh` (target `raster_fuzzer`)

## 理由
cairo M（Fix font options leak in cairo-surface.c）在 cairo_surface_destroy() 中新增：若 surface->has_font_options，则调用 _cairo_font_options_fini(&surface->font_options) 释放已拷贝的字体选项（cairo-surface.c:986-987）。该标志只在 cairo_surface_set_font_options() 中被置 TRUE（cairo-surface.c:1610-1611）。OSS-Fuzz 的 raster_fuzzer 从不调用 cairo_surface_set_font_options()，因此它销毁的每个 surface 的 has_font_options 都是 FALSE，新增的销毁期所有权/清理分支（986-987）永不执行。H 不存在（无真实 OSS-Fuzz 修复），构造的 harness 更新会在 raster_fuzzer 中给 surface 设置字体选项后再销毁。M^1 的 destroy 无此分支，故 introduced=true。属于隐式 lifecycle 退化（销毁期所有权清理未被测试）。

## Rationale
cairo M ('Fix font options leak in cairo-surface.c') adds to cairo_surface_destroy(): if surface->has_font_options, call _cairo_font_options_fini(&surface->font_options) to free the copied font options (cairo-surface.c:986-987). The flag is set TRUE only by cairo_surface_set_font_options() (cairo-surface.c:1610-1611). The OSS-Fuzz raster_fuzzer never calls cairo_surface_set_font_options(), so every surface it destroys has has_font_options == FALSE and the new destroy-time ownership/cleanup branch (986-987) is never executed. There is no real OSS-Fuzz H; a counterfactual harness update sets font options on a surface before destroying it. M^1 has no such branch, hence introduced=true. Silent lifecycle degradation (destroy-time ownership cleanup untested).

## 证据
- M 4c1987b0 adds `if (surface->has_font_options) _cairo_font_options_fini(&surface->font_options);` at src/cairo-surface.c:986-987
- has_font_options is set TRUE only in cairo_surface_set_font_options() (src/cairo-surface.c:1610-1611)
- raster_fuzzer.c calls cairo_surface_destroy() but never cairo_surface_set_font_options()
- grep of the harness for set_font_options -> none
- M^1 7bf743a9 cairo_surface_destroy() has no font-options cleanup

## 说明
harness 取 oss-fuzz projects/cairo@bd4572dda（2023-01-02，M=2023-09-17 之前最近一次 cairo harness 修订），是变更时真实存在的 h(M^1)。

