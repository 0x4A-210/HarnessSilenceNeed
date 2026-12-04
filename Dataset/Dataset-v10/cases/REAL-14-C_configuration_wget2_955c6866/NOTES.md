# REAL-NEW-14: wget2 Configuration

## 项目信息 / Project Information
- **项目**: wget2
- **OSS-Fuzz Fix Commit**: 955c6866
- **修复类型**: configuration

## 退化分类 / Degradation Classification
- **退化类型**: configuration
- **显式/隐式**: silent
- **本次引入/非本次**: introduced

## 退化描述 / Degradation Description

### 中文描述
该case来自OSS-Fuzz commit 955c6866，修复了wget2项目的构建问题。
退化维度为configuration，属于silent/introduced类别。

### English Description
This case is from OSS-Fuzz commit 955c6866, fixing build issues in project wget2.
Degradation dimension: configuration, category: silent/introduced.

## 修复措施 / Fix Applied

详见 input/change.diff

## Harness信息 / Harness Information
- **Harness位置**: TBD (需分析build.sh确定)
- **Harness文件**: TBD

## 相关文件 / Related Files
- projects/wget2/build.sh
- input/change.diff

## 参考 / References
- OSS-Fuzz commit: 955c6866
- 上游项目: https://github.com/google/oss-fuzz/commit/955c6866
