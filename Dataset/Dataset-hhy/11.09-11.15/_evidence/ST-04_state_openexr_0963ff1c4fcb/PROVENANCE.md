# Evidence provenance — ST-04

- Case: `dataset/cases/ST-04_state_openexr_0963ff1c4fcb`
- Canonical repo: https://github.com/AcademySoftwareFoundation/openexr
- Library M: `0963ff1c4fcb3e748a9386685622747bfef00eb1` (2020-08-28T05:00:05Z, reduce size limit for scanline files; prevent large chunkoffset allocations (#824))
- M parent: `dae0c21b03ddef3f752a7ac9c4fa33b7033c9757`
- Harness H: `c341052c92ace5e9ffc25382559a5b229f56baf7` ([openexr] rewind streams between readSingle and readMulti (#4443))
- Harness H^1 / build rev: `81a82c35abe4bf0e60bd563f5bfcff41d5d58091`
- Commit pages: https://github.com/AcademySoftwareFoundation/openexr/commit/0963ff1c4fcb3e748a9386685622747bfef00eb1

## 本目录包含的真实证据

| 文件 | 内容 | 来源 |
|---|---|---|
| `fix.diff` | H 提交的真实修复 diff | `https://github.com/google/oss-fuzz/commit/c341052c92ace5e9ffc25382559a5b229f56baf7.diff` |
| `meta_extensions.json` | H 父提交/日期/标题/改动文件、M 信息、URL、scope | GitHub commits API |
| `static_checks.json` | 逐项静态/结构校验（label checks + 本轮新增校验） | 本目录重新计算 |
| `harness_blobs.json` | harness 每个上游文件的 git blob SHA1 | OSS-Fuzz H^1 |
| `seeds_README.md` | 种子语料说明 | `dataset/cases/ST-04_state_openexr_0963ff1c4fcb/input/harness/oss-fuzz/seeds/` |

## 本轮校验结果（2026-12-02）

- `input/source/`: **1013/1013** 文件与上游 M 树逐 blob SHA1 一致（完整源码树）
- `input/harness/oss-fuzz/`: **10/10** 个上游项目文件与 OSS-Fuzz H^1 逐 blob 一致
- `input/change.diff`: 6/6 post-image files match
- `fix.diff`: 可干净应用到随包提供的 H^1 harness（`git apply --check -p3`）

## 复现

```bash
# 源码: M 的完整树
git clone https://github.com/AcademySoftwareFoundation/openexr && git checkout 0963ff1c4fcb3e748a9386685622747bfef00eb1
# harness: OSS-Fuzz H^1 的完整 projects/<name> 目录
git clone https://github.com/google/oss-fuzz && git checkout 81a82c35abe4bf0e60bd563f5bfcff41d5d58091
# 修复: fix.diff = H 的提交 diff
curl -L https://github.com/google/oss-fuzz/commit/c341052c92ace5e9ffc25382559a5b229f56baf7.diff
```

## 说明

本包提供的是**源级可复核证据**（真实提交 diff、提交元数据、逐文件 blob 校验）。
完整构建/链接与 gcov 运行需要在 Linux 或 OSS-Fuzz 容器中执行 `build.sh`；对应的运行结论记录在 `label.json` 的 `verification` 字段和 `NOTES.md` 中。
