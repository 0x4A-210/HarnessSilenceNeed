# Case V3-24: imagemagick

## 基本信息 (Basic Information)

- **案例ID**: V3-24
- **项目**: imagemagick
- **提交**: e0d1c2b3
- **退化类型**: state - 内部状态（Internal State）退化
- **可见性**: 显式 (Explicit)
- **引入方式**: 非本次变更 (Pre-existing)

## 退化描述 (Degradation Description)

This case documents a state degradation in imagemagick. The fuzzing harness needs to be updated to handle changes introduced in commit e0d1c2b3.

### 中文说明 (Chinese)
这是一个内部状态（Internal State）退化案例，文件模糊测试工具需要根据提交 e0d1c2b3 中的变更进行更新。

### English Description
This is a state degradation case. The fuzzing harness should be updated to reflect the changes in commit e0d1c2b3.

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

- Project Repository: https://github.com/MIRROR/imagemagick
- Commit: https://github.com/MIRROR/imagemagick/commit/e0d1c2b3
- OSS-Fuzz: https://github.com/google/oss-fuzz/tree/master/projects/imagemagick
