# REAL-NEW-02: giflib API Degradation (C++ Standard)

## 项目信息 / Project Information
- **项目**: giflib
- **类型**: GIF image library
- **OSS-Fuzz Fix Commit**: 3ac8afdef5c131162598d7c80d2e41fa74159fb0
- **修复日期**: 2026-11-09

## 退化分类 / Degradation Classification
- **退化类型**: API (api)
- **显式/隐式**: explicit (编译失败)
- **本次引入/非本次**: introduced (本次依赖更新引入)

## 退化描述 / Degradation Description

### 中文描述
libprotobuf-mutator升级到bundled protobuf v29.x，该版本依赖abseil库的模板特性（如`absl::in_place_type_t`），要求最低C++17标准。harness的build.sh仍使用C++14编译，导致编译失败。

### English Description
libprotobuf-mutator upgraded to bundle protobuf v29.x, which depends on abseil template features (e.g., `absl::in_place_type_t`) requiring C++17 minimum. The harness build.sh still used C++14, causing build failure.

## 修复措施 / Fix Applied

修改编译标准从C++14到C++17：
```bash
# Before
-std=c++14

# After
-std=c++17
```

## 退化证据 / Degradation Evidence

### 编译错误信号
修复前编译protobuf target会失败，提示abseil需要C++17特性。

### 变更对比
**修复前**:
```bash
$CXX $CXXFLAGS $LIB_FUZZING_ENGINE -DNDEBUG -std=c++14 ...
```

**修复后**:
```bash
$CXX $CXXFLAGS $LIB_FUZZING_ENGINE -DNDEBUG -std=c++17 ...
```

## Harness信息 / Harness Information
- **Harness位置**: OSS-Fuzz repository (oss)
- **Harness文件**:
  - `dgif_protobuf_target.cc` - protobuf-based fuzzer
  - `dgif_fuzz_common.cc` - common fuzzing logic
  - `ProtoToGif.cpp` - proto to GIF converter

## 相关文件 / Related Files
- `projects/giflib/build.sh` - 构建脚本

## 参考 / References
- OSS-Fuzz PR: #16494
- libprotobuf-mutator with protobuf v29.x bundle
