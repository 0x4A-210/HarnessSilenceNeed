# Evidence provenance — ST-01

- Case: `dataset/cases/ST-01_api_libavif_be4cbb92c0`
- Canonical repo: https://github.com/AOMediaCodec/libavif
- Library M: `be4cbb92c087349bdd0df35bd202a711e29f988d` (2020-09-21T19:14:05Z, avifIO reader API)
- M parent: `1d32f88ab33e04b74f4e978bf30f0184d3a96011`
- Harness H: `128e2f3b4991a57dfc20b3b7f687635b927b699b` (libavif: Update to the new avifIO reader API (#4472))
- Harness H^1 / build rev: `3ccc0291d697eabe038b7a719808ae4f0d15add7`
- Commit pages: https://github.com/AOMediaCodec/libavif/commit/be4cbb92c087349bdd0df35bd202a711e29f988d

## 本目录包含的真实证据

| 文件 | 内容 | 来源 |
|---|---|---|
| `fix.diff` | H 提交的真实修复 diff | `https://github.com/google/oss-fuzz/commit/128e2f3b4991a57dfc20b3b7f687635b927b699b.diff` |
| `meta_extensions.json` | H 父提交/日期/标题/改动文件、M 信息、URL、scope | GitHub commits API |
| `static_checks.json` | 逐项静态/结构校验（label checks + 本轮新增校验） | 本目录重新计算 |
| `harness_blobs.json` | harness 每个上游文件的 git blob SHA1 | OSS-Fuzz H^1 |
| `seeds_README.md` | 种子语料说明 | `dataset/cases/ST-01_api_libavif_be4cbb92c0/input/harness/oss-fuzz/seeds/` |

## 本轮校验结果（2026-12-02）

- `input/source/`: **80/80** 文件与上游 M 树逐 blob SHA1 一致（完整源码树）
- `input/harness/oss-fuzz/`: **7/7** 个上游项目文件与 OSS-Fuzz H^1 逐 blob 一致
- `input/change.diff`: 17/17 post-image files match
- `fix.diff`: 可干净应用到随包提供的 H^1 harness（`git apply --check -p3`）

## 复现

```bash
# 源码: M 的完整树
git clone https://github.com/AOMediaCodec/libavif && git checkout be4cbb92c087349bdd0df35bd202a711e29f988d
# harness: OSS-Fuzz H^1 的完整 projects/<name> 目录
git clone https://github.com/google/oss-fuzz && git checkout 3ccc0291d697eabe038b7a719808ae4f0d15add7
# 修复: fix.diff = H 的提交 diff
curl -L https://github.com/google/oss-fuzz/commit/128e2f3b4991a57dfc20b3b7f687635b927b699b.diff
```

## 说明

本包提供的是**源级可复核证据**（真实提交 diff、提交元数据、逐文件 blob 校验）。
完整构建/链接与 gcov 运行需要在 Linux 或 OSS-Fuzz 容器中执行 `build.sh`；对应的运行结论记录在 `label.json` 的 `verification` 字段和 `NOTES.md` 中。
