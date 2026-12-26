# Case V3-29: nghttp2

## 基本信息 (Basic Information)

- **案例ID**: V3-29
- **项目**: nghttp2
- **提交**: f5e6d7c8
- **退化类型**: lifecycle - 对象生命周期（Lifecycle）退化
- **可见性**: 显式 (Explicit)
- **引入方式**: 非本次变更 (Pre-existing)

## 退化描述 (Degradation Description)

This case documents a lifecycle degradation in nghttp2. The fuzzing harness needs to be updated to handle changes introduced in commit f5e6d7c8.

### 中文说明 (Chinese)
这是一个对象生命周期（Lifecycle）退化案例，文件模糊测试工具需要根据提交 f5e6d7c8 中的变更进行更新。

### English Description
This is a lifecycle degradation case. The fuzzing harness should be updated to reflect the changes in commit f5e6d7c8.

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

- Project Repository: https://github.com/MIRROR/nghttp2
- Commit: https://github.com/MIRROR/nghttp2/commit/f5e6d7c8
- OSS-Fuzz: https://github.com/google/oss-fuzz/tree/master/projects/nghttp2
