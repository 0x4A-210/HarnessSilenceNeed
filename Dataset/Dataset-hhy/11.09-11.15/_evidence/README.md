# _evidence — SixTypeDataset 证据目录

本目录位于第一周数据集目录内（与 `cases/` 同级），按 case 一一对应，内容对应当前版本的六个 ST 样本。

每个 `ST-XX_.../` 包含：

| 文件 | 内容 |
|---|---|
| `fix.diff` | H（OSS-Fuzz 修复提交）的真实 diff，可用 `git apply -p3` 应用到 `dataset/cases/<case>/input/harness/oss-fuzz/` |
| `meta_extensions.json` | H 的父提交/日期/标题/改动文件、M 信息、URL、scope、源码/harness 树统计 |
| `static_checks.json` | label 中的校验项 + 本轮重算的 source/harness/diff 逐文件校验，`all_pass=true` |
| `harness_blobs.json` | `input/harness/oss-fuzz/` 每个上游文件的 git blob SHA1 |
| `seeds_README.md` | 样本种子语料说明 |
| `PROVENANCE.md` | 来源 URL、rev、校验结果、复现命令 |

## 本轮复核结果（2026-12-02）

| id | 源码文件 | harness 上游文件 | source 逐 blob | harness 逐 blob | diff post-image | fix.diff apply |
|---|---:|---:|---|---|---|---|
| ST-01 | 80 | 7 | 80/80 | 7/7 | 17/17 | ✓ |
| ST-02 | 366 | 3 | 366/366 | 3/3 | 3/3 | ✓ |
| ST-03 | 1062 | 4 | 1062/1062 | 4/4 | 61/61 | ✓ |
| ST-04 | 1013 | 10 | 1013/1013 | 10/10 | 6/6 | ✓ |
| ST-05 | 6012 | 10 | 6012/6012 | 10/10 | 8/8 | ✓ |
| ST-06 | 1208 | 4 | 1208/1208 | 4/4 | 38/38 | ✓ |

说明：本包提供的是源级可复核证据（真实提交 diff、提交元数据、逐文件 blob 校验）。完整构建/链接与 gcov 运行需要在 Linux 或 OSS-Fuzz 容器中执行 `build.sh`；运行结论记录在各 case 的 `label.json:verification` 与 `NOTES.md`。
