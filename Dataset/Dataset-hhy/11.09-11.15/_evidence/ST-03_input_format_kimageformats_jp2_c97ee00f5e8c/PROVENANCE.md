# Evidence provenance — ST-03

- Case: `dataset/cases/ST-03_input_format_kimageformats_jp2_c97ee00f5e8c`
- Canonical repo: https://github.com/KDE/kimageformats
- Library M: `c97ee00f5e8c0c1caf836fa68416157b1a153e3a` (2025-01-05T10:36:21Z, Add JPEG 2000 support)
- M parent: `e6a0f8758b5fc62f569635df971e06b8ff9ac365`
- Harness H: `34680de685c4977e0080c31af1e4bea8fe0c050a` (KImageFormats: add JPEG 2000 plugin (#12893))
- Harness H^1 / build rev: `b3a20232ce1039ca66f920fb6175e1bc43dd82eb`
- Commit pages: https://github.com/KDE/kimageformats/commit/c97ee00f5e8c0c1caf836fa68416157b1a153e3a

## 本目录包含的真实证据

| 文件 | 内容 | 来源 |
|---|---|---|
| `fix.diff` | H 提交的真实修复 diff | `https://github.com/google/oss-fuzz/commit/34680de685c4977e0080c31af1e4bea8fe0c050a.diff` |
| `meta_extensions.json` | H 父提交/日期/标题/改动文件、M 信息、URL、scope | GitHub commits API |
| `static_checks.json` | 逐项静态/结构校验（label checks + 本轮新增校验） | 本目录重新计算 |
| `harness_blobs.json` | harness 每个上游文件的 git blob SHA1 | OSS-Fuzz H^1 |
| `seeds_README.md` | 种子语料说明 | `dataset/cases/ST-03_input_format_kimageformats_jp2_c97ee00f5e8c/input/harness/oss-fuzz/seeds/` |

## 本轮校验结果（2026-12-02）

- `input/source/`: **1062/1062** 文件与上游 M 树逐 blob SHA1 一致（完整源码树）
- `input/harness/oss-fuzz/`: **4/4** 个上游项目文件与 OSS-Fuzz H^1 逐 blob 一致
- `input/change.diff`: 61/61 post-image files match
- `fix.diff`: 可干净应用到随包提供的 H^1 harness（`git apply --check -p3`）

## 复现

```bash
# 源码: M 的完整树
git clone https://github.com/KDE/kimageformats && git checkout c97ee00f5e8c0c1caf836fa68416157b1a153e3a
# harness: OSS-Fuzz H^1 的完整 projects/<name> 目录
git clone https://github.com/google/oss-fuzz && git checkout b3a20232ce1039ca66f920fb6175e1bc43dd82eb
# 修复: fix.diff = H 的提交 diff
curl -L https://github.com/google/oss-fuzz/commit/34680de685c4977e0080c31af1e4bea8fe0c050a.diff
```

## 说明

本包提供的是**源级可复核证据**（真实提交 diff、提交元数据、逐文件 blob 校验）。
完整构建/链接与 gcov 运行需要在 Linux 或 OSS-Fuzz 容器中执行 `build.sh`；对应的运行结论记录在 `label.json` 的 `verification` 字段和 `NOTES.md` 中。
