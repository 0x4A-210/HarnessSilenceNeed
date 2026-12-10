# REAL-NEW-21: libvips Input Format

## 项目信息 / Project Information
- **项目**: libvips
- **OSS-Fuzz Fix Commit**: c683ac07
- **修复类型**: input_format

## 退化分类 / Degradation Classification
- **退化类型**: input_format
- **显式/隐式**: silent
- **本次引入/非本次**: preexisting

## 退化描述 / Degradation Description

### 中文描述
该case来自OSS-Fuzz commit c683ac07，修复了libvips项目的构建问题。
退化维度为input_format，属于silent/preexisting类别。

### English Description
This case is from OSS-Fuzz commit c683ac07, fixing build issues in project libvips.
Degradation dimension: input_format, category: silent/preexisting.

## 修复措施 / Fix Applied

详见 input/change.diff

## Harness信息 / Harness Information
- **Harness位置**: TBD (需分析build.sh确定)
- **Harness文件**: TBD

## 相关文件 / Related Files
- projects/libvips/build.sh
- input/change.diff

## 参考 / References
- OSS-Fuzz commit: c683ac07
- 上游项目: https://github.com/google/oss-fuzz/commit/c683ac07
