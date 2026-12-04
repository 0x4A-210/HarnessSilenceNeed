# SN-13 — libraw @ 8382fac2d053

- label: **positive** / silent / type `mix` / introduced_by_this_change = False
- M: `8382fac2d053c2d107444beaf297d145d52f36b6`  (Version suffix changed to RC1)
- M^1: `25836e711c3de05f6b09d6f8cb64d96d63600281`
- H: `5f4bb59dc6f4d6a305e2be62db36ecb628ca2ecc` (OSS-Fuzz harness fix)
- H^1: `a065702de6a51fe3ef975153c54cc8aa49aec385` (old harness revision)
- source: `input/source/` = 213 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/libraw/libraw_fuzzer.cc`, `projects/libraw/build.sh` (target `libraw_fuzzer`)

## 理由
OSS-Fuzz 旧 libraw_fuzzer.cc 在 unpack 成功后直接进入 process，从不调用 unpack_thumb()、raw2image() 或 free_image()，缩略图解析和 raw-image 转换这两条 API 路径及其图像缓冲生命周期都未被驱动。H（5f4bb59dc，2022-10-19，'Improve a bit the libraw fuzzer'）在 unpack 后增加 unpack_thumb()、raw2image()、free_image()。两个维度（缺失 API + 图像生命周期未管理）都必须补，缺陷是 harness 自身的，与库 M 无关，M^1 上同样存在，故 introduced=false。属于隐式 mix（api + lifecycle）。

## Rationale
The old OSS-Fuzz libraw_fuzzer.cc goes straight from unpack() to process(); it never calls unpack_thumb(), raw2image(), or free_image(), so the thumbnail and raw-image APIs and their image-buffer lifecycle are never driven. H (5f4bb59dc, 2022-10-19, 'Improve a bit the libraw fuzzer') adds unpack_thumb(), raw2image(), and free_image() after unpack. Both dimensions (missing APIs + unmanaged image lifecycle) are required; the defect is harness-side and present at M^1, hence introduced=false. Silent mix (api + lifecycle).

## 证据
- H^1 libraw_fuzzer.cc calls open_buffer/unpack/process only; no unpack_thumb/raw2image/free_image
- H 5f4bb59dc adds `lib_raw.unpack_thumb()`, `lib_raw.raw2image()`, `lib_raw.free_image()`
- H diff is harness-only; the same gap exists at M^1

