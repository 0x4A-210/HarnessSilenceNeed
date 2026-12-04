# Evidence provenance — ST-02

- Case: `dataset/cases/ST-02_configuration_yara_1b2989eee3e8`
- Canonical repo: https://github.com/VirusTotal/yara
- Library M: `1b2989eee3e8c3ecb223640b7694a722bc5808ef` (2022-12-19T19:31:00Z, Merge Makefile.am into a single file (#1811))
- M parent: `2dd6526f501c2f3c8282f8982eaee3898eaf951a`
- Harness H: `35a9f36803ab3ebf19b19ce1f8f168c5b7be485c` (yara: fix build (#9252))
- Harness H^1 / build rev: `0eb5e001be631f31ec86d3ef03059ae4ccadc8ec`
- Commit pages: https://github.com/VirusTotal/yara/commit/1b2989eee3e8c3ecb223640b7694a722bc5808ef

## 本目录包含的真实证据

| 文件 | 内容 | 来源 |
|---|---|---|
| `fix.diff` | H 提交的真实修复 diff | `https://github.com/google/oss-fuzz/commit/35a9f36803ab3ebf19b19ce1f8f168c5b7be485c.diff` |
| `meta_extensions.json` | H 父提交/日期/标题/改动文件、M 信息、URL、scope | GitHub commits API |
| `static_checks.json` | 逐项静态/结构校验（label checks + 本轮新增校验） | 本目录重新计算 |
| `harness_blobs.json` | harness 每个上游文件的 git blob SHA1 | OSS-Fuzz H^1 |
| `seeds_README.md` | 种子语料说明 | `dataset/cases/ST-02_configuration_yara_1b2989eee3e8/input/harness/oss-fuzz/seeds/` |

## 本轮校验结果（2026-12-02）

- `input/source/`: **366/366** 文件与上游 M 树逐 blob SHA1 一致（完整源码树）
- `input/harness/oss-fuzz/`: **3/3** 个上游项目文件与 OSS-Fuzz H^1 逐 blob 一致
- `input/change.diff`: 3/3 post-image files match
- `fix.diff`: 可干净应用到随包提供的 H^1 harness（`git apply --check -p3`）

## 复现

```bash
# 源码: M 的完整树
git clone https://github.com/VirusTotal/yara && git checkout 1b2989eee3e8c3ecb223640b7694a722bc5808ef
# harness: OSS-Fuzz H^1 的完整 projects/<name> 目录
git clone https://github.com/google/oss-fuzz && git checkout 0eb5e001be631f31ec86d3ef03059ae4ccadc8ec
# 修复: fix.diff = H 的提交 diff
curl -L https://github.com/google/oss-fuzz/commit/35a9f36803ab3ebf19b19ce1f8f168c5b7be485c.diff
```

## 说明

本包提供的是**源级可复核证据**（真实提交 diff、提交元数据、逐文件 blob 校验）。
完整构建/链接与 gcov 运行需要在 Linux 或 OSS-Fuzz 容器中执行 `build.sh`；对应的运行结论记录在 `label.json` 的 `verification` 字段和 `NOTES.md` 中。
