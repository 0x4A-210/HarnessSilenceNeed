# REAL-NEW-07: angle API

## 项目信息 / Project Information
- **项目**: angle
- **OSS-Fuzz Fix Commit**: 037aba9e
- **修复类型**: api

## 退化分类 / Degradation Classification
- **退化类型**: api
- **显式/隐式**: explicit
- **本次引入/非本次**: preexisting

## 退化描述 / Degradation Description

### 中文描述
该case来自OSS-Fuzz commit 037aba9e，修复了angle项目的构建问题。
退化维度为api，属于explicit/preexisting类别。

### English Description
This case is from OSS-Fuzz commit 037aba9e, fixing build issues in project angle.
Degradation dimension: api, category: explicit/preexisting.

## 修复措施 / Fix Applied

详见 input/change.diff

## Harness信息 / Harness Information
- **Harness位置**: TBD (需分析build.sh确定)
- **Harness文件**: TBD

## 相关文件 / Related Files
- projects/angle/build.sh
- input/change.diff

## 参考 / References
- OSS-Fuzz commit: 037aba9e
- 上游项目: https://github.com/google/oss-fuzz/commit/037aba9e
