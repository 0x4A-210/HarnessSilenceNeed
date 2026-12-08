# SN-10 — libexif @ cf37dc7934bb

- label: **positive** / silent / type `api` / introduced_by_this_change = False
- M: `cf37dc7934bbb10dc5d0c17db260a25aa2831595`  (cast to unsigned int before shifting left)
- M^1: `75aa73267fdb1e0ebfbc00369e7312bac43d0566`
- H: `1e9cae0bdf7bc2d81c8acfd8669e4681e322a885` (OSS-Fuzz harness fix)
- H^1: `96c9cd26c2e77a85f5ade9e50296edd20b64cac6` (old harness revision)
- source: `input/source/` = 182 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/libexif/exif_loader_fuzzer.cc`, `projects/libexif/build.sh` (target `exif_loader_fuzzer`)

## 理由
OSS-Fuzz 旧 exif_loader_fuzzer.cc 用 exif_loader_new/parse/write 和 exif_data_foreach_content 遍历普通 IFD 条目，但从不调用 exif_data_get_mnote_data 及 exif_mnote_data_* 系列，因此 libexif 的 MakerNote 解析（exif-mnote-data-canon.c、exif-mnote-data-olympus.c 等）完全没有被驱动。H（1e9cae0bd，2020-01-28，'also fuzz exif makernotes'）新增 test_exif_data() 遍历每个 MakerNote 条目并调用 name/title/description/value。该缺口自 harness 创建起就存在，与库 M 无关，M^1 上同样存在，故 introduced=false。属于隐式 api 退化。

## Rationale
The old OSS-Fuzz exif_loader_fuzzer.cc walks ordinary IFD entries via exif_data_foreach_content but never calls exif_data_get_mnote_data or the exif_mnote_data_* API, so libexif's MakerNote parsers (exif-mnote-data-canon.c, -olympus.c, ...) are never driven. H (1e9cae0bd, 2020-01-28, 'also fuzz exif makernotes') adds test_exif_data(), which walks every MakerNote entry calling name/title/description/value. The gap predates M and is present at M^1, hence introduced=false. Silent api degradation.

## 证据
- H^1 harness has no exif_data_get_mnote_data / exif_mnote_data_* calls
- H 1e9cae0bd adds test_exif_data() and calls it after exif_data_foreach_content
- H diff is harness-only (projects/libexif); the same gap exists at M^1

