# Evidence provenance — ST-06

- Case: `dataset/cases/ST-06_mix_kimageformats_iff_4f2f2425d3a9`
- Canonical repo: https://github.com/KDE/kimageformats
- Library M: `4f2f2425d3a93182bab80bc9e41d6429ea531c21` (2025-07-01T21:59:03Z, IFF: read only support to Interchange Format Files)
- M parent: `e6357c22f7ce4c982a903dd842d0e73f1f6a0ef5`
- Harness H: `610682b4cf5b47db9bcac6aed0a87b9778f7b0b4` (KImageFormat: Add IFF plugin support (#13509))
- Harness H^1 / build rev: `5cf3a0fa033814842081ce240ae96b5fbcc4fad5`
- Commit pages: https://github.com/KDE/kimageformats/commit/4f2f2425d3a93182bab80bc9e41d6429ea531c21

## 本目录包含的真实证据

| 文件 | 内容 | 来源 |
|---|---|---|
| `fix.diff` | H 提交的真实修复 diff | `https://github.com/google/oss-fuzz/commit/610682b4cf5b47db9bcac6aed0a87b9778f7b0b4.diff` |
| `meta_extensions.json` | H 父提交/日期/标题/改动文件、M 信息、URL、scope | GitHub commits API |
| `static_checks.json` | 逐项静态/结构校验（label checks + 本轮新增校验） | 本目录重新计算 |
| `harness_blobs.json` | harness 每个上游文件的 git blob SHA1 | OSS-Fuzz H^1 |
| `seeds_README.md` | 种子语料说明 | `dataset/cases/ST-06_mix_kimageformats_iff_4f2f2425d3a9/input/harness/oss-fuzz/seeds/` |

## 本轮校验结果（2026-12-02）

- `input/source/`: **1208/1208** 文件与上游 M 树逐 blob SHA1 一致（完整源码树）
- `input/harness/oss-fuzz/`: **4/4** 个上游项目文件与 OSS-Fuzz H^1 逐 blob 一致
- `input/change.diff`: 38/38 post-image files match
- `fix.diff`: 可干净应用到随包提供的 H^1 harness（`git apply --check -p3`）

## 复现

```bash
# 源码: M 的完整树
git clone https://github.com/KDE/kimageformats && git checkout 4f2f2425d3a93182bab80bc9e41d6429ea531c21
# harness: OSS-Fuzz H^1 的完整 projects/<name> 目录
git clone https://github.com/google/oss-fuzz && git checkout 5cf3a0fa033814842081ce240ae96b5fbcc4fad5
# 修复: fix.diff = H 的提交 diff
curl -L https://github.com/google/oss-fuzz/commit/610682b4cf5b47db9bcac6aed0a87b9778f7b0b4.diff
```

## 说明

本包提供的是**源级可复核证据**（真实提交 diff、提交元数据、逐文件 blob 校验）。
完整构建/链接与 gcov 运行需要在 Linux 或 OSS-Fuzz 容器中执行 `build.sh`；对应的运行结论记录在 `label.json` 的 `verification` 字段和 `NOTES.md` 中。
