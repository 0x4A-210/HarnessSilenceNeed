# REAL-NEW-13: wget API

## 项目信息 / Project Information
- **项目**: wget
- **OSS-Fuzz Fix Commit**: ee971a87
- **修复类型**: api

## 退化分类 / Degradation Classification
- **退化类型**: api
- **显式/隐式**: silent
- **本次引入/非本次**: introduced

## 退化描述 / Degradation Description

### 中文描述
该case来自OSS-Fuzz commit ee971a87，修复了wget项目的构建问题。
退化维度为api，属于silent/introduced类别。

### English Description
This case is from OSS-Fuzz commit ee971a87, fixing build issues in project wget.
Degradation dimension: api, category: silent/introduced.

## 修复措施 / Fix Applied

详见 input/change.diff

## Harness信息 / Harness Information
- **Harness位置**: TBD (需分析build.sh确定)
- **Harness文件**: TBD

## 相关文件 / Related Files
- projects/wget/build.sh
- input/change.diff

## 参考 / References
- OSS-Fuzz commit: ee971a87
- 上游项目: https://github.com/google/oss-fuzz/commit/ee971a87
