# Evidence provenance — ST-05

- Case: `dataset/cases/ST-05_lifecycle_postgresql_b406478b87e2`
- Canonical repo: https://github.com/postgres/postgres
- Library M: `b406478b87e2234c0be4ca4105eee3bb466a646b` (2021-08-05T21:37:09Z, process startup: Always call Init[Auxiliary]Process() before BaseInit().)
- M parent: `0de13bbc47d19c95de132cc85c341fdab079c170`
- Harness H: `0ec1cb2549775c68bac6f446818668784d131ad9` ([PostgreSQL] Fix in FuzzerInitialize (Postgres commit b406478b87e2234c0be4ca4105eee3bb466a646b). (#6470))
- Harness H^1 / build rev: `052c88de73b82e510287412cda2b74e30a85e309`
- Commit pages: https://github.com/postgres/postgres/commit/b406478b87e2234c0be4ca4105eee3bb466a646b

## 本目录包含的真实证据

| 文件 | 内容 | 来源 |
|---|---|---|
| `fix.diff` | H 提交的真实修复 diff | `https://github.com/google/oss-fuzz/commit/0ec1cb2549775c68bac6f446818668784d131ad9.diff` |
| `meta_extensions.json` | H 父提交/日期/标题/改动文件、M 信息、URL、scope | GitHub commits API |
| `static_checks.json` | 逐项静态/结构校验（label checks + 本轮新增校验） | 本目录重新计算 |
| `harness_blobs.json` | harness 每个上游文件的 git blob SHA1 | OSS-Fuzz H^1 |
| `seeds_README.md` | 种子语料说明 | `dataset/cases/ST-05_lifecycle_postgresql_b406478b87e2/input/harness/oss-fuzz/seeds/` |

## 本轮校验结果（2026-12-02）

- `input/source/`: **6012/6012** 文件与上游 M 树逐 blob SHA1 一致（完整源码树）
- `input/harness/oss-fuzz/`: **10/10** 个上游项目文件与 OSS-Fuzz H^1 逐 blob 一致
- `input/change.diff`: 8/8 post-image files match
- `fix.diff`: 可干净应用到随包提供的 H^1 harness（`git apply --check -p3`）

## 复现

```bash
# 源码: M 的完整树
git clone https://github.com/postgres/postgres && git checkout b406478b87e2234c0be4ca4105eee3bb466a646b
# harness: OSS-Fuzz H^1 的完整 projects/<name> 目录
git clone https://github.com/google/oss-fuzz && git checkout 052c88de73b82e510287412cda2b74e30a85e309
# 修复: fix.diff = H 的提交 diff
curl -L https://github.com/google/oss-fuzz/commit/0ec1cb2549775c68bac6f446818668784d131ad9.diff
```

## 说明

本包提供的是**源级可复核证据**（真实提交 diff、提交元数据、逐文件 blob 校验）。
完整构建/链接与 gcov 运行需要在 Linux 或 OSS-Fuzz 容器中执行 `build.sh`；对应的运行结论记录在 `label.json` 的 `verification` 字段和 `NOTES.md` 中。
