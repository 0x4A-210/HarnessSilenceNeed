# REAL-NEW-05: rabbitmq-c Mix

## 项目信息 / Project Information
- **项目**: rabbitmq-c
- **OSS-Fuzz Fix Commit**: 992ce89a
- **修复类型**: mix

## 退化分类 / Degradation Classification
- **退化类型**: mix
- **显式/隐式**: explicit
- **本次引入/非本次**: introduced

## 退化描述 / Degradation Description

### 中文描述
该case来自OSS-Fuzz commit 992ce89a，修复了rabbitmq-c项目的构建问题。
退化维度为mix，属于explicit/introduced类别。

### English Description
This case is from OSS-Fuzz commit 992ce89a, fixing build issues in project rabbitmq-c.
Degradation dimension: mix, category: explicit/introduced.

## 修复措施 / Fix Applied

详见 input/change.diff

## Harness信息 / Harness Information
- **Harness位置**: TBD (需分析build.sh确定)
- **Harness文件**: TBD

## 相关文件 / Related Files
- projects/rabbitmq-c/build.sh
- input/change.diff

## 参考 / References
- OSS-Fuzz commit: 992ce89a
- 上游项目: https://github.com/google/oss-fuzz/commit/992ce89a
