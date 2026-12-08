# REAL-NEW-15: xmlsec Input Format

## 项目信息 / Project Information
- **项目**: xmlsec
- **OSS-Fuzz Fix Commit**: fc21ff33
- **修复类型**: input_format

## 退化分类 / Degradation Classification
- **退化类型**: input_format
- **显式/隐式**: silent
- **本次引入/非本次**: introduced

## 退化描述 / Degradation Description

### 中文描述
该case来自OSS-Fuzz commit fc21ff33，修复了xmlsec项目的构建问题。
退化维度为input_format，属于silent/introduced类别。

### English Description
This case is from OSS-Fuzz commit fc21ff33, fixing build issues in project xmlsec.
Degradation dimension: input_format, category: silent/introduced.

## 修复措施 / Fix Applied

详见 input/change.diff

## Harness信息 / Harness Information
- **Harness位置**: TBD (需分析build.sh确定)
- **Harness文件**: TBD

## 相关文件 / Related Files
- projects/xmlsec/build.sh
- input/change.diff

## 参考 / References
- OSS-Fuzz commit: fc21ff33
- 上游项目: https://github.com/google/oss-fuzz/commit/fc21ff33
