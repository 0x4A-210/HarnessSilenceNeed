# V3-159 — libraw @ fde7ad289c3e

- label: **positive** / silent / type `configuration` / introduced_by_this_change = False
- M: `fde7ad289c3ec218bdfa064b28fe301428b38a01`  (Fixed possible out-of-buffer reads in Nikon makernotes parser)
- M^1: `693ce5ed17dc847965e6ea996be3a7cc34b26062`
- H: `e3aaf609aaed957051ac0cb2ff5a778cdecd3af4` (OSS-Fuzz harness fix)
- H^1: `e3d89bccafd3e29dc19befaef98ddddde8174f1c` (old harness revision)
- source: `input/source/` = 202 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/libraw/libraw_fuzzer.cc`, `projects/libraw/build.sh` (target `libraw_fuzzer`)

## 理由
OSS-Fuzz 旧 libraw_fuzzer.cc 只 open_buffer/unpack/process，LibRaw 的 output_params（aber、user_mul、gamm、bright、threshold、use_auto_wb、output_color、user_flip、user_black、user_sat、auto_bright_thr、adjust_maximum_thr、fbdd_noiserd）全部保持默认值，依赖这些运行期选项的后处理分支从未被选中。H（e3aaf609a，2022-03-31，'Improve a bit the coverage of libraw's fuzzer'）用 FuzzedDataProvider 设置所有参数并从剩余字节取 payload。该缺口是 harness 配置维度缺失，与库 M 无关，M^1 上同样存在，故 introduced=false。属于隐式 configuration 退化。

## Rationale
The old OSS-Fuzz libraw_fuzzer.cc only open_buffer/unpack/process; LibRaw output_params (aber, user_mul, gamm, bright, threshold, use_auto_wb, output_color, user_flip, user_black, user_sat, auto_bright_thr, adjust_maximum_thr, fbdd_noiserd) stay at defaults, so post-processing branches selected by these runtime options are never taken. H (e3aaf609a, 2022-03-31, 'Improve a bit the coverage of libraw's fuzzer') sets all of them via FuzzedDataProvider and splits the payload. Harness configuration gap, independent of M and present at M^1, hence introduced=false. Silent configuration degradation.

## 证据
- H^1 fuzzer only calls open_buffer/unpack/process and sets no output_params
- H e3aaf609a adds fdp.Consume* assignments for 13 output_params fields and a remaining-bytes payload
- H diff is harness-only; the same gap exists at M^1

