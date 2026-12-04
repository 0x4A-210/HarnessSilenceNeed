# REAL-NEW-10: monero Lifecycle

## 项目信息 / Project Information
- **项目**: monero
- **OSS-Fuzz Fix Commit**: 2cc3fa48
- **修复类型**: lifecycle

## 退化分类 / Degradation Classification
- **退化类型**: lifecycle
- **显式/隐式**: explicit
- **本次引入/非本次**: preexisting

## 退化描述 / Degradation Description

### 中文描述
该case来自OSS-Fuzz commit 2cc3fa48，修复了monero项目的构建问题。
退化维度为lifecycle，属于explicit/preexisting类别。

### English Description
This case is from OSS-Fuzz commit 2cc3fa48, fixing build issues in project monero.
Degradation dimension: lifecycle, category: explicit/preexisting.

## 修复措施 / Fix Applied

详见 input/change.diff

## Harness信息 / Harness Information
- **Harness位置**: TBD (需分析build.sh确定)
- **Harness文件**: TBD

## 相关文件 / Related Files
- projects/monero/build.sh
- input/change.diff

## 参考 / References
- OSS-Fuzz commit: 2cc3fa48
- 上游项目: https://github.com/google/oss-fuzz/commit/2cc3fa48
