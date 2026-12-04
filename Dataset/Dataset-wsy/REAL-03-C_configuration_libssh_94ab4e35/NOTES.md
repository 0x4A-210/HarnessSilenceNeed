# REAL-NEW-03: libssh Build Configuration

## 项目信息 / Project Information
- **项目**: libssh
- **OSS-Fuzz Fix Commit**: 94ab4e35
- **修复类型**: configuration

## 退化分类 / Degradation Classification
- **退化类型**: configuration
- **显式/隐式**: explicit
- **本次引入/非本次**: introduced

## 退化描述 / Degradation Description

### 中文描述
该case来自OSS-Fuzz commit 94ab4e35，修复了libssh项目的构建问题。
退化维度为configuration，属于explicit/introduced类别。

### English Description
This case is from OSS-Fuzz commit 94ab4e35, fixing build issues in project libssh.
Degradation dimension: configuration, category: explicit/introduced.

## 修复措施 / Fix Applied

详见 input/change.diff

## Harness信息 / Harness Information
- **Harness位置**: TBD (需分析build.sh确定)
- **Harness文件**: TBD

## 相关文件 / Related Files
- projects/libssh/build.sh
- input/change.diff

## 参考 / References
- OSS-Fuzz commit: 94ab4e35
- 上游项目: https://github.com/google/oss-fuzz/commit/94ab4e35
