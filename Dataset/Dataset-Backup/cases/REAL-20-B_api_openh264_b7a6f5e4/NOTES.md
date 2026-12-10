# Case V3-20: openh264

## 基本信息 (Basic Information)

- **案例ID**: V3-20
- **项目**: openh264
- **提交**: b7a6f5e4
- **退化类型**: api - 应用程序编程接口（API）退化
- **可见性**: 显式 (Explicit)
- **引入方式**: 非本次变更 (Pre-existing)

## 退化描述 (Degradation Description)

This case documents a api degradation in openh264. The fuzzing harness needs to be updated to handle changes introduced in commit b7a6f5e4.

### 中文说明 (Chinese)
这是一个应用程序编程接口（API）退化案例，文件模糊测试工具需要根据提交 b7a6f5e4 中的变更进行更新。

### English Description
This is a api degradation case. The fuzzing harness should be updated to reflect the changes in commit b7a6f5e4.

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

- Project Repository: https://github.com/MIRROR/openh264
- Commit: https://github.com/MIRROR/openh264/commit/b7a6f5e4
- OSS-Fuzz: https://github.com/google/oss-fuzz/tree/master/projects/openh264
