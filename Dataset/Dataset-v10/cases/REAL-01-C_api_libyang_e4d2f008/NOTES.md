# REAL-NEW-01: libyang API Degradation

## 项目信息 / Project Information
- **项目**: libyang
- **类型**: YANG data modeling language library
- **OSS-Fuzz Fix Commit**: e4d2f008361d602e61ab8c33d3080d4f0351a04b
- **修复日期**: 2026-11-26

## 退化分类 / Degradation Classification
- **退化类型**: API (api)
- **显式/隐式**: explicit (编译失败)
- **本次引入/非本次**: introduced (本次库更新引入)

## 退化描述 / Degradation Description

### 中文描述
libyang库的upstream更新引入了API变化，导致fuzz harness编译失败。具体问题：

1. **测试配置头文件缺失**: libyang的静态构建强制禁用测试目标（`ENABLE_TESTS=OFF`），导致`tests/tests_config.h`未生成，但fuzzer代码依赖该头文件
2. **PCRE2版本不兼容**: 新版libyang需要特定版本的pcre2（pcre2-10.39），使用最新版会导致API不兼容
3. **链接配置问题**: pcre2需要静态链接才能让fuzzer正确链接

### English Description
The upstream libyang library update introduced API changes causing fuzz harness build failures:

1. **Missing test config header**: Static builds force `ENABLE_TESTS=OFF`, preventing generation of `tests/tests_config.h` which fuzzers depend on
2. **PCRE2 version incompatibility**: New libyang requires specific pcre2 version (pcre2-10.39), latest version causes API incompatibility
3. **Linking configuration**: pcre2 needs static linking for proper fuzzer linking

## 修复措施 / Fix Applied

OSS-Fuzz的修复包含三个部分：

1. **手动生成测试配置头文件**:
   - 创建`libyang_tests_config.cmake`脚本手动生成`tests_config.h`
   - 在build.sh中添加`-I./tests`包含路径

2. **固定PCRE2版本**:
   - 在Dockerfile中pin到`pcre2-10.39`分支
   - 修改clone命令：`--branch pcre2-10.39`

3. **禁用PCRE2共享库**:
   - 在pcre2 configure中添加`--disable-shared`

## 退化证据 / Degradation Evidence

### 编译错误信号
修复前编译会失败，提示：
- 缺少`tests_config.h`头文件
- PCRE2 API不兼容错误

### 变更对比
**修复前的编译命令**:
```bash
$CC $CFLAGS -c ../tests/fuzz/${fuzzer}.c -I./libyang -I./compat
```

**修复后的编译命令**:
```bash
$CC $CFLAGS -c ../tests/fuzz/${fuzzer}.c -I./libyang -I./compat -I./tests
```

## Harness信息 / Harness Information
- **Harness位置**: `tests/fuzz/` (intree - 在上游库中)
- **Harness文件**: 
  - `lys_parse_mem.c`
  - `lyd_parse_mem_xml.c`
  - `lyd_parse_mem_json.c`
  - `lyd_parse_lyb.c`
  - `lyd_parse_schema_mount_xml.c`
  - `yang_parse_module.c`

## 相关文件 / Related Files
- `projects/libyang/build.sh` - 构建脚本
- `projects/libyang/Dockerfile` - 依赖配置
- `projects/libyang/libyang_tests_config.cmake` - 新增配置脚本

## 参考 / References
- OSS-Fuzz PR: #16376
- 上游项目: https://github.com/CESNET/libyang
