# V3-153 — kimageformats @ 4f2f2425d3a9

- label: **positive** / silent / type `mix[configuration,input_format]` / introduced_by_this_change = true
- change: [KDE/kimageformats@4f2f2425d3a9](https://github.com/KDE/kimageformats/commit/4f2f2425d3a93182bab80bc9e41d6429ea531c21) — IFF: read only support to Interchange Format Files (2025-07-01)
- origin: upstream; route: historical_harness_fix; gt: historical_fix
- harness: oss ['projects/kimageformats/build.sh', 'projects/kimageformats/kimgio_fuzzer.cc'] (target `kimgio_iff_fuzzer`)
- M^1 / H^1: [e6357c22f7ce](https://github.com/KDE/kimageformats/commit/e6357c22f7ce4c982a903dd842d0e73f1f6a0ef5) / [5cf3a0fa0338](https://github.com/google/oss-fuzz/commit/5cf3a0fa033814842081ce240ae96b5fbcc4fad5)
- fix H: [google/oss-fuzz@610682b4cf5b](https://github.com/google/oss-fuzz/commit/610682b4cf5b47db9bcac6aed0a87b9778f7b0b4) (patch: `_evidence/ST-06_mix_kimageformats_iff_4f2f2425d3a9/fix.diff`，相对 `SixTypeDataset_submit/`)

## 理由

kimageformats M 新增 IFF 解析器，并把 `IFFChunk` 的共享实现放在 `chunks.cpp`。OSS-Fuzz 旧 `build.sh` 既没有 `IFFHandler` 目标，也没有把 `chunks.cpp` 编进链接。只加目标会因 `IFFChunk` 符号未定义而链接失败；只加 `chunks.cpp` 则 IFF 仍然 0 覆盖。H 同时加目标和 `chunks.cpp`，两个组分都必需，属于本次引入的 mix[configuration,input_format]。

## Rationale

kimageformats M adds the IFF parser and puts the shared IFFChunk implementation in chunks.cpp. The old OSS-Fuzz build.sh has neither an IFFHandler target nor chunks.cpp in the link line. Adding only the target fails to link (undefined IFFChunk symbols); adding only chunks.cpp leaves IFF at 0 coverage. H adds both, so this is mix[configuration,input_format] introduced by M.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "not_run",
  "h(M^1) x lib(M)": "not_run (old target set has no IFFHandler)",
  "h(fix) x lib(M)": "ok (minimal IFFHandler driver + gcov)"
 },
 "fuzz_M": "gap lines covered: 0/3 (1 seed replay); crashes: 0",
 "with_fix": "gap lines covered: 3/3 (1 seed replay); crashes: 0",
 "mix_evidence": {
  "h(fix:only configuration) x lib(M)": "no IFF target -> 0/3",
  "h(fix:only input_format) x lib(M)": "link failure: undefined IFFChunk symbols"
 },
 "verdict": "PASS"
}
```

## 讲解 

**新增 IFF 解析器：目标没加、依赖文件也没编**：阳性 · 隐式 · 本次引入 · mix[configuration, input_format]

> kimageformats M 新增 IFF 解析器，并把 `IFFChunk` 的共享实现放在 `chunks.cpp`。OSS-Fuzz 旧 `build.sh` 既没有 `IFFHandler` 目标，也没有把 `chunks.cpp` 编进链接。只修一头都不够。

### 1. 库改了什么（`input/change.diff`）

M 新增了 IFF 解析器 `src/imageformats/iff.cpp`（362 行）、共享 chunk 实现 `src/imageformats/chunks.cpp`（1414 行）及 `chunks_p.h`、`iff_p.h`，并注册成 Qt 图像插件 `kimg_iff`。注意插件把 `iff.cpp` **和** `chunks.cpp` 一起列为源文件：

```diff
diff --git a/src/imageformats/CMakeLists.txt b/src/imageformats/CMakeLists.txt
--- a/src/imageformats/CMakeLists.txt
+++ b/src/imageformats/CMakeLists.txt
@@ -84,6 +84,10 @@ endif()
 
 ##################################
 
+kimageformats_add_plugin(kimg_iff SOURCES iff.cpp chunks.cpp)
+
+##################################
+
 if (LibJXL_FOUND AND LibJXLThreads_FOUND AND LibJXLCMS_FOUND)
     kimageformats_add_plugin(kimg_jxl SOURCES jxl.cpp microexif.cpp)
```

diff 中其余 30 多个文件是测试图片。对 fuzzing 有意义的核心是：**新解析器类 `IFFHandler`**（`iff.cpp`）和它依赖的 **`IFFChunk` 共享实现**（`chunks.cpp`）。

### 2. 原来的 harness（`input/harness/oss-fuzz/`）

`kimgio_fuzzer.cc`（H^1）与 ST-03 相同：构建期用 `-DHANDLER=<类名>` 选择 `QImageIOHandler` 子类。

```cpp
extern "C" int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    int argc = 0;
    QCoreApplication a(argc, nullptr);

    QImageIOHandler* handler = new HANDLER();

    QImage i;
    QBuffer b;
    b.setData((const char *)data, size);
    b.open(QIODevice::ReadOnly);
    handler->setDevice(&b);
    handler->canRead();
    handler->read(&i);

    delete handler;

    return 0;
}
```

`build.sh` 同时卡住两头：

```bash
HANDLER_TYPES="ANIHandler ani
        QAVIFHandler avif
        QDDSHandler dds
        EXRHandler exr
        HDRHandler hdr
        HEIFHandler heif
        QJpegXLHandler jxl
        ..."
```

- `HANDLER_TYPES` 里**没有 `IFFHandler iff`** → 不会生成 `kimgio_iff_fuzzer`；
- 每个目标的编译/链接行只包含 `$format.cpp`、`scanlineconverter.cpp`、`microexif.cpp`，**没有 `chunks.cpp`** → 即使手工加 IFF 目标，`IFFChunk` 的符号也找不到。

### 3. 为什么 harness 出问题了

两个 blocker 互相遮挡：

1. **input_format 组分**：没有 IFF 目标 → 没有 fuzzer 会 `new IFFHandler()`，`iff.cpp` 的入口完全不可达；
2. **configuration 组分**：`iff.cpp` 依赖 `chunks.cpp` 里的 `IFFChunk` 实现，但旧编译行不包含它 → 只把目标加进名单，链接会报 `undefined reference to IFFChunk::...`。

半修复实测：

| 半修复 | 结果 |
|---|---|
| 只加 `IFFHandler`（不加 `chunks.cpp`） | 链接失败：`undefined reference to 'IFFChunk::chunks() const'` 等 |
| 只加 `chunks.cpp`（不加 `IFFHandler`） | 没有 IFF 目标，覆盖率仍 0/3 |

`label.json` 的 `gap.lines`（变更后行号）在复验中的命中次数：

| 缺口行 | 代码 | 原目标集（fuzz_M） | 修复后（with_fix） |
|---|---|---|---|
| `iff.cpp:96` | `auto chunks = IFFChunk::fromDevice(device, &ok);` | 0 | 1 |
| `iff.cpp:135` | `auto forms = d->searchForms<FORMChunk>();` | 0 | 1 |
| `chunks.cpp:148` | `IFFChunk::ChunkList IFFChunk::search(const QByteArray &cid, const ChunkList &chunks)` | 0 | 12 |

（1 个 seed `ps_testcard_rgb_amiga.iff` 的确定性回放；修复后 `canRead=1 read=1`，解出 131×131。）

**边界**：本轮没有完整构建 Qt6 版的 `kimgio_iff_fuzzer`，覆盖率来自最小 `IFFHandler` driver（直接 `canRead()`/`read()`）的 gcov；半修复的链接失败是真实执行结果。

### 4. 怎么修（`_evidence/ST-06_mix_kimageformats_iff_4f2f2425d3a9/fix.diff`）

H 同时补两个组分：① `HANDLER_TYPES` 加 `IFFHandler iff`；② 通用驱动的编译行追加 `chunks.cpp`；③ include 列表加 `iff_p.h`。

```diff
diff --git a/projects/kimageformats/build.sh b/projects/kimageformats/build.sh
--- a/projects/kimageformats/build.sh
+++ b/projects/kimageformats/build.sh
@@ -161,6 +161,7 @@ HANDLER_TYPES="ANIHandler ani
         EXRHandler exr
         HDRHandler hdr
         HEIFHandler heif
+        IFFHandler iff
         JP2Handler jp2
         QJpegXLHandler jxl
@@ -186,7 +187,7 @@ echo "$HANDLER_TYPES" | while read class format; do
   ...
-  $CXX $CXXFLAGS ... $SRC/kimageformats/src/imageformats/$format.cpp $SRC/kimageformats/src/imageformats/scanlineconverter.cpp $SRC/kimageformats/src/imageformats/microexif.cpp ...
+  $CXX $CXXFLAGS ... $SRC/kimageformats/src/imageformats/$format.cpp $SRC/kimageformats/src/imageformats/scanlineconverter.cpp $SRC/kimageformats/src/imageformats/microexif.cpp $SRC/kimageformats/src/imageformats/chunks.cpp ...
```
（超长链接行有节选，实质变化是追加 `chunks.cpp`。）

```diff
diff --git a/projects/kimageformats/kimgio_fuzzer.cc b/projects/kimageformats/kimgio_fuzzer.cc
--- a/projects/kimageformats/kimgio_fuzzer.cc
+++ b/projects/kimageformats/kimgio_fuzzer.cc
@@ -34,6 +34,7 @@
 #include "exr_p.h"
 #include "hdr_p.h"
 #include "heif_p.h"
+#include "iff_p.h"
 #include "jp2_p.h"
 #include "jxl_p.h"
```

### 5. 为什么是这个标签

- **阳性**：不改 `build.sh`，IFF 解析器没有任何 fuzz 目标；只修一半也仍然不行（链接失败或 0 覆盖）。
- **隐式**：其它 per-format 目标照常构建，编译/运行不报错，只能靠覆盖率发现。
- **本次引入**：缺口行（`iff.cpp`、`chunks.cpp`）都是 M 新增的代码，M^1 中不存在（`applies_to_parent=false`）。
- **mix[configuration, input_format]**：两个维度缺一不可——`configuration` 组分是 `chunks.cpp` 没有进编译/链接；`input_format` 组分是 `IFFHandler` 没有进目标名单。半修复实测：只加目标链接失败，只加 `chunks.cpp` 仍 0/3。
