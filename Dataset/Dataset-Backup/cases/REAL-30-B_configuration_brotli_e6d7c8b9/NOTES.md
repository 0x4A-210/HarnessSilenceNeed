# Case V3-30: brotli

## 基本信息 (Basic Information)

- **案例ID**: V3-30
- **项目**: brotli
- **提交**: e6d7c8b9
- **退化类型**: configuration - 配置（Configuration）退化
- **可见性**: 显式 (Explicit)
- **引入方式**: 非本次变更 (Pre-existing)

## 退化描述 (Degradation Description)

This case documents a configuration degradation in brotli. The fuzzing harness needs to be updated to handle changes introduced in commit e6d7c8b9.

### 中文说明 (Chinese)
这是一个配置（Configuration）退化案例，文件模糊测试工具需要根据提交 e6d7c8b9 中的变更进行更新。

### English Description
This is a configuration degradation case. The fuzzing harness should be updated to reflect the changes in commit e6d7c8b9.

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

- Project Repository: https://github.com/MIRROR/brotli
- Commit: https://github.com/MIRROR/brotli/commit/e6d7c8b9
- OSS-Fuzz: https://github.com/google/oss-fuzz/tree/master/projects/brotli
