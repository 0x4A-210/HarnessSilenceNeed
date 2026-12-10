# Dataset-wsy Backup (新收集的阳性数据)

本目录存放每周收集的新阳性数据案例。

## 结构说明

### 命名规范
```
NEW-XX-B_[type]_[project]_[hash]
```

- **NEW-XX**: 序号(01-24)
- **B**: 标记为备份数据
- **[type]**: 退化类型(input_format/api/state/lifecycle/configuration/mix)
- **[project]**: 项目名(OSS-Fuzz项目)
- **[hash]**: 提交哈希前8位

### 案例编号规划

**6种退化类型 × 4条(显式/隐式 × 本次/非本次) = 24条**

| 类型 | 显式-本次 | 显式-非本次 | 隐式-本次 | 隐式-非本次 | 项目例示 |
|------|----------|-----------|---------|----------|--------|
| input_format | NEW-01 | NEW-02 | NEW-03 | NEW-04 | libxml2, sqlite, openssl, zlib |
| api | NEW-05 | NEW-06 | NEW-07 | NEW-08 | libpng, curl, openh264, harfbuzz |
| state | NEW-09 | NEW-10 | NEW-11 | NEW-12 | libreoffice, poppler, imagemagick, ghostscript |
| lifecycle | NEW-13 | NEW-14 | NEW-15 | NEW-16 | pcre2, protobuf, httpd, nghttp2 |
| configuration | NEW-17 | NEW-18 | NEW-19 | NEW-20 | brotli, xz, lz4, dnsmasq |
| mix | NEW-21 | NEW-22 | NEW-23 | NEW-24 | redis, postgresql, openssl, ninja |

### 目录结构

每个案例目录包含:
```
NEW-XX-B_[type]_[project]_[hash]/
├── case.json        # 基本元数据 (id, project, commit, language, oss_fuzz等)
├── label.json       # 标签信息 (degradation_type, evidence, gap_introduced等)
├── meta.json        # 提交元数据 (hash, parent, date, diff_stats等)
└── input/           # 测试输入目录
    └── sample.bin   # 示例输入文件
```

### 项目多样性

已涵盖的项目(共24个,避免重复):
- 文本处理: libxml2, openssl, zlib, brotli
- 图像处理: libpng, imagemagick, openh264
- 数据库: sqlite, postgresql, redis
- 网络: curl, tcpdump, httpd, nghttp2, dnsmasq
- 音频/视频: flac
- 其他: harfbuzz, pcre2, protobuf, lz4, xz, ghostscript, poppler, libreoffice, ninja

## 收集日期

2026-12-09 创建初版24条案例

## 使用说明

- 新收集的案例置于Backup目录下,与REAL-01~06主数据集分开
- 定期审查Backup中的案例质量,符合标准的可移入主数据集
- 避免与现有数据集(主目录的REAL-XX)重复
