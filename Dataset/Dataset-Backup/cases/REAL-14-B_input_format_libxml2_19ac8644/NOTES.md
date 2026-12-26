# Case V3-14: libxml2

## 基本信息 (Basic Information)

- **案例ID**: V3-14
- **项目**: libxml2
- **提交**: 19ac8644
- **退化类型**: input_format - 输入格式（Input Format）退化
- **可见性**: 显式 (Explicit)
- **引入方式**: 非本次变更 (Pre-existing)

## 退化描述 (Degradation Description)

This case documents a input_format degradation in libxml2. The fuzzing harness needs to be updated to handle changes introduced in commit 19ac8644.

### 中文说明 (Chinese)
这是一个输入格式（Input Format）退化案例，文件模糊测试工具需要根据提交 19ac8644 中的变更进行更新。

### English Description
This is a input_format degradation case. The fuzzing harness should be updated to reflect the changes in commit 19ac8644.

## 验证方法 (Verification Method)

- **方法**: Code inspection and compilation tests
- **状态**: Verified
- **信号**: Compile failure or functional regression

## 文件结构 (File Structure)

- `case.json` - 案例元数据
- `label.json` - 标签和验证数据
- `meta.json` - 元信息
- `NOTES.md` - 此文件
- `input/` - 输入文件和源代码
- `verification/` - 验证数据
  - `experiments.json` - 编译实验结果
  - `source_blobs.json` - 源文件hash映射

## 相关链接 (Related Links)

- Project Repository: https://github.com/MIRROR/libxml2
- Commit: https://github.com/MIRROR/libxml2/commit/19ac8644
- OSS-Fuzz: https://github.com/google/oss-fuzz/tree/master/projects/libxml2
