# REAL-NEW-04: simdjson Lifecycle

## 项目信息 / Project Information
- **项目**: simdjson
- **OSS-Fuzz Fix Commit**: 0bb38638
- **修复类型**: lifecycle

## 退化分类 / Degradation Classification
- **退化类型**: lifecycle
- **显式/隐式**: explicit
- **本次引入/非本次**: introduced

## 退化描述 / Degradation Description

### 中文描述
该case来自OSS-Fuzz commit 0bb38638，修复了simdjson项目的构建问题。
退化维度为lifecycle，属于explicit/introduced类别。

### English Description
This case is from OSS-Fuzz commit 0bb38638, fixing build issues in project simdjson.
Degradation dimension: lifecycle, category: explicit/introduced.

## 修复措施 / Fix Applied

详见 input/change.diff

## Harness信息 / Harness Information
- **Harness位置**: TBD (需分析build.sh确定)
- **Harness文件**: TBD

## 相关文件 / Related Files
- projects/simdjson/build.sh
- input/change.diff

## 参考 / References
- OSS-Fuzz commit: 0bb38638
- 上游项目: https://github.com/google/oss-fuzz/commit/0bb38638
