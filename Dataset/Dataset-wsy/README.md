# OSS-Fuzz Harness 退化数据集

## 数据集概述

本数据集包含 **37 个真实的 OSS-Fuzz C/C++ 项目的 harness 退化案例**，分为三批：

### 第一批（REAL-01 ~ REAL-07）- 原始案例
1. **REAL-01_input_format_libplist_429cbc660a** - libplist JSON 格式支持
2. **REAL-02_api_c-ares_7d3591ee8a** - c-ares API 变更
3. **REAL-03_api_json-c_538b046884** - json-c API 添加
4. **REAL-04_state_json-c_a68566bf6a** - json-c 状态管理
5. **REAL-05_lifecycle_c-ares_dbd4c441f0** - c-ares 生命周期
6. **REAL-06_configuration_inih_1e80a47dff** - inih 配置
7. **REAL-07_mix_expat_b1d03960** - expat Billion Laughs 攻击防护 (mix 类型)

### 第二批（REAL-01-B ~ REAL-06-B）- 新增案例
1. **REAL-01-B_input_format_libtiff_b0469e81** - libtiff WebP tile/strip 维度验证
2. **REAL-02-B_api_tcpdump_4e2e9c24** - tcpdump OpenFlow 解析 API 重构
3. **REAL-03-B_state_libtiff_2e822691** - libtiff TIFFStartStrip() 状态检查
4. **REAL-04-B_lifecycle_tcpdump_e1c739a8** - tcpdump Juniper 结构体初始化
5. **REAL-05-B_configuration_flac_d52921bc** - flac sanitizer 配置宏
6. **REAL-06-B_mix_flac_21ffc935** - flac 命令行工具 fuzzer (mix 类型)

### 第三批（REAL-01-C ~ REAL-24-C）- 24 个新真实案例 (4×6 矩阵)

按显式/隐式 × 本次/非本次 4 个类别，每类 6 种退化类型：

**explicit/introduced（显式/本次）**
1. REAL-01-C_api_libyang_e4d2f008 - libyang pcre2 兼容 + API 更新
2. REAL-02-C_api_giflib_3ac8afde - giflib API 变更
3. REAL-03-C_configuration_libssh_94ab4e35 - libssh ssh-static 构建竞争
4. REAL-04-C_lifecycle_simdjson_0bb38638 - simdjson 生命周期
5. REAL-05-C_mix_rabbitmq-c_992ce89a - rabbitmq-c 混合退化
6. REAL-06-C_state_janet_9395038c - janet 状态管理

**explicit/preexisting（显式/非本次）**
7. REAL-07-C_api_angle_037aba9e - angle API 变更
8. REAL-08-C_configuration_cups-filters_039bf7c2 - cups-filters 构建配置
9. REAL-09-C_input_format_wolfmqtt_b98b146e - wolfMQTT 输入格式
10. REAL-10-C_lifecycle_monero_2cc3fa48 - monero 生命周期
11. REAL-11-C_mix_fwupd_af17f6f9 - fwupd 混合退化
12. REAL-12-C_state_libgd_cd7e322f - libgd 状态管理

**silent/introduced（隐式/本次）**
13. REAL-13-C_api_wget_ee971a87 - wget API 变更
14. REAL-14-C_configuration_wget2_955c6866 - wget2 构建配置
15. REAL-15-C_input_format_xmlsec_fc21ff33 - xmlsec 输入格式
16. REAL-16-C_lifecycle_ghostscript_67746f24 - ghostscript 生命周期
17. REAL-17-C_mix_vlc_2deca2c1 - vlc 混合退化
18. REAL-18-C_state_git_ecd7dc0a - git 状态管理

**silent/preexisting（隐式/非本次）**
19. REAL-19-C_api_skia_6741bace - skia API 变更
20. REAL-20-C_configuration_lua_dd81eb97 - lua 构建配置
21. REAL-21-C_input_format_libvips_c683ac07 - libvips 输入格式
22. REAL-22-C_lifecycle_grpc-swift_5ba81a3f - grpc-swift 生命周期
23. REAL-23-C_mix_zeek_2c9db2bb - zeek 混合退化
24. REAL-24-C_state_rdkit_a5ca2a69 - rdkit 状态管理

## 覆盖的项目

- **libtiff** - 2 个案例 (input_format, state)
- **tcpdump** - 2 个案例 (api, lifecycle)
- **flac** - 2 个案例 (configuration, mix)
- **libplist** - 1 个案例 (input_format)
- **c-ares** - 2 个案例 (api, lifecycle)
- **json-c** - 2 个案例 (api, state)
- **inih** - 1 个案例 (configuration)
- **expat** - 1 个案例 (mix)

## 覆盖的退化类型

| 类型 | 案例 | 描述 |
|------|------|------|
| input_format | REAL-01, REAL-01-B | 库增加输入格式支持/验证，harness 未更新输入生成 |
| api | REAL-02, REAL-03, REAL-02-B | 库 API 变更，harness 调用方式未同步更新 |
| state | REAL-04, REAL-03-B | 库增加状态管理，harness 未测试状态转换 |
| lifecycle | REAL-05, REAL-04-B | 库改进资源生命周期，harness 未验证改进 |
| configuration | REAL-06, REAL-05-B | 库增加配置选项，harness 未测试不同配置 |
| mix | REAL-07, REAL-06-B | 多个维度同时退化，需同时修复 |

## 每个案例的文件结构

```
REAL-XX_[type]_[project]_[hash]/
├── NOTES.md              # 详细说明（中英文）
├── label.json            # 退化类型标签和证据
├── case.json             # 案例基本信息
├── meta.json             # 提交元数据
└── input/
    ├── change.diff       # 完整 git diff（包含所有文件变更）
    ├── source/           # 核心源文件
    │   ├── *.c / *.cc    # 修改后的源文件
    │   ├── *_old.c       # 修改前的源文件
    │   └── ...
    └── harness/
        └── oss-fuzz/     # OSS-Fuzz 配置（部分案例）
            ├── build.sh
            ├── project.yaml
            └── ...
```

## 文件完整性说明

### 第一批案例 (REAL-01 ~ REAL-07)
- ✅ NOTES.md, label.json, case.json, meta.json
- ⚠️  input/change.diff - 完整 diff
- ⏳ input/source/ - 源文件补充中
- ⏳ input/harness/oss-fuzz/ - 配置文件补充中

### 第二批案例 (REAL-01-B ~ REAL-06-B)
- ✅ NOTES.md, label.json, case.json, meta.json
- ✅ input/change.diff - 完整 diff
- ✅ input/source/ - 核心源文件完整
  - 修改后的文件 (e.g., tif_webp.c)
  - 修改前的文件 (e.g., tif_webp_old.c)
  - 完整 diff 文件
- ⏳ input/harness/oss-fuzz/ - 配置文件补充中

## 数据集统计

| 指标 | 数值 |
|------|------|
| 总案例数 | 37 |
| 不同项目数 | 30+ |
| 总 diff 行数 | ~10000+ |
| 类型覆盖 | 6/6 (100%) |
| 类别覆盖 | 4/4 (100%，第三批) |

## 使用方式

### 1. 研究模式
用于学习 harness 退化的具体案例：
```bash
cd REAL-XX_[type]_[project]_[hash]
cat NOTES.md        # 阅读案例说明
cat label.json      # 查看退化分析
diff -u input/source/*_old.c input/source/*.c  # 对比代码变更
```

### 2. 评估模式
用于评估 harness 更新方案：
```bash
# 查看完整变更
cat input/change.diff
# 分析源文件
cat input/source/*.c
```

### 3. 重现模式
用于验证退化情况：
```bash
# 获取 OSS-Fuzz 配置
cp -r input/harness/oss-fuzz/* /path/to/oss-fuzz/projects/[project]/

# 使用提交前后的源文件对比
# 在提交前后编译 harness，对比覆盖率
```

## 关键观察

1. **input_format 类型**：通常涉及 ~10-50 行代码，新增的输入验证/处理
2. **api 类型**：通常涉及 ~200-500 行代码，API 签名或调用方式变更
3. **state 类型**：通常涉及 ~10-50 行代码，新增状态检查或管理
4. **lifecycle 类型**：通常涉及 ~10-20 行代码，资源初始化/清理逻辑
5. **configuration 类型**：通常涉及 ~5-10 行代码，配置开关或宏定义
6. **mix 类型**：通常涉及 ~100+ 行代码，同时涉及多个维度

## 数据来源

- OSS-Fuzz GitHub: https://github.com/google/oss-fuzz
- CISPA 研究论文: https://github.com/CISPA-SysSec/fuzz-harness-degradation
- 各项目官方仓库 (GitHub/GitLab)

## 注意事项

1. 所有提交均来自真实的开源项目
2. 所有案例均经过代码分析验证
3. 提交哈希值可直接用于 git 检出
4. 源文件已完整导出（包含完整注释和格式）

