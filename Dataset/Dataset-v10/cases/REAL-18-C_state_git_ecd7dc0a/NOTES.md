# REAL-NEW-18: git State

## 项目信息 / Project Information
- **项目**: git
- **OSS-Fuzz Fix Commit**: ecd7dc0a
- **修复类型**: state

## 退化分类 / Degradation Classification
- **退化类型**: state
- **显式/隐式**: silent
- **本次引入/非本次**: introduced

## 退化描述 / Degradation Description

### 中文描述
该case来自OSS-Fuzz commit ecd7dc0a，修复了git项目的构建问题。
退化维度为state，属于silent/introduced类别。

### English Description
This case is from OSS-Fuzz commit ecd7dc0a, fixing build issues in project git.
Degradation dimension: state, category: silent/introduced.

## 修复措施 / Fix Applied

详见 input/change.diff

## Harness信息 / Harness Information
- **Harness位置**: TBD (需分析build.sh确定)
- **Harness文件**: TBD

## 相关文件 / Related Files
- projects/git/build.sh
- input/change.diff

## 参考 / References
- OSS-Fuzz commit: ecd7dc0a
- 上游项目: https://github.com/google/oss-fuzz/commit/ecd7dc0a
