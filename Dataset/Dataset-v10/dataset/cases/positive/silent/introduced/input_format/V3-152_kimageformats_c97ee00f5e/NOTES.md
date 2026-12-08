# V3-152 — kimageformats @ c97ee00f5e8c

- label: **positive** / silent / type `input_format` / introduced_by_this_change = true
- change: [KDE/kimageformats@c97ee00f5e8c](https://github.com/KDE/kimageformats/commit/c97ee00f5e8c0c1caf836fa68416157b1a153e3a) — Add JPEG 2000 support (2025-01-05)
- origin: upstream; route: historical_harness_fix; gt: historical_fix
- harness: oss ['projects/kimageformats/build.sh', 'projects/kimageformats/kimgio_fuzzer.cc'] (target `kimgio_jp2_fuzzer`)
- M^1 / H^1: [e6a0f8758b5f](https://github.com/KDE/kimageformats/commit/e6a0f8758b5fc62f569635df971e06b8ff9ac365) / [b3a20232ce10](https://github.com/google/oss-fuzz/commit/b3a20232ce1039ca66f920fb6175e1bc43dd82eb)
- fix H: [google/oss-fuzz@34680de685c4](https://github.com/google/oss-fuzz/commit/34680de685c4977e0080c31af1e4bea8fe0c050a) (patch: `_evidence/ST-03_input_format_kimageformats_jp2_c97ee00f5e8c/fix.diff`，相对 `SixTypeDataset_submit/`)

## 理由

kimageformats 的 M 新增 JPEG 2000 解码器，但 OSS-Fuzz 的 `build.sh` 按 `HANDLER_TYPES` 逐个生成 per-format fuzzer。旧列表没有 `JP2Handler`，因此新解析器永远收不到输入；H 在第二天把 `JP2Handler` 加进列表。属于本次引入的隐式 input_format 缺口。

## Rationale

kimageformats M adds a JPEG 2000 decoder, but the OSS-Fuzz build.sh generates one fuzzer per format from HANDLER_TYPES. The old list has no JP2Handler, so the new parser never receives input; H adds JP2Handler the next day. Silent input_format gap introduced by M.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "not_run",
  "h(M^1) x lib(M)": "not_run (old target set has no JP2Handler)",
  "h(fix) x lib(M)": "ok (minimal JP2Handler driver + gcov)"
 },
 "fuzz_M": "gap lines covered: 0/4 (1 seed replay); crashes: 0",
 "with_fix": "gap lines covered: 4/4 (1 seed replay); crashes: 0",
 "verdict": "PASS"
}
```

## 讲解 

**新增 JP2 解码器，但 fuzzer 目标列表里没有它**：阳性 · 隐式 · 本次引入 · input_format

> kimageformats 的 M 新增 JPEG 2000 解码器，但 OSS-Fuzz 的 `build.sh` 按 `HANDLER_TYPES` 逐个生成 per-format fuzzer。旧列表没有 `JP2Handler`，因此新解析器永远收不到输入。

### 1. 库改了什么（`input/change.diff`）

M 新增了 JP2 解码器 `src/imageformats/jp2.cpp`（848 行）及 `jp2_p.h`，并在 `src/imageformats/CMakeLists.txt` 里把它注册成 Qt 图像插件 `kimg_jp2`：

```diff
diff --git a/src/imageformats/CMakeLists.txt b/src/imageformats/CMakeLists.txt
--- a/src/imageformats/CMakeLists.txt
+++ b/src/imageformats/CMakeLists.txt
@@ -86,6 +86,12 @@ if (LibJXL_FOUND AND LibJXLThreads_FOUND)
     endif()
 endif()
 
+if (OpenJPEG_FOUND)
+    kimageformats_add_plugin(kimg_jp2 SOURCES jp2.cpp scanlineconverter.cpp)
+    target_include_directories(kimg_jp2 PRIVATE ${OPENJPEG_INCLUDE_DIRS})
+    target_link_libraries(kimg_jp2 PRIVATE ${OPENJPEG_LIBRARIES})
+endif()
+
 ##################################
```

顶层 CMake 同时新增了 `KIMAGEFORMATS_JP2` 选项和 `find_package(OpenJPEG)`；diff 里的其余 50 多个文件是测试图片。对 fuzzing 有意义的核心只有：**新解析器类 `JP2Handler`** 和它的入口文件 `jp2.cpp`。

### 2. 原来的 harness（`input/harness/oss-fuzz/`）

`kimgio_fuzzer.cc`（H^1）是一个“编译期选择 handler”的通用驱动：构建时用 `-DHANDLER=<类名>` 指定要 fuzz 的 `QImageIOHandler` 子类。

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

`build.sh` 则按 `HANDLER_TYPES` 列表，为每个 `(类名, 格式名)` 组合生成一个 `kimgio_<format>_fuzzer`：

```bash
HANDLER_TYPES="ANIHandler ani
        QAVIFHandler avif
        QDDSHandler dds
        EXRHandler exr
        HDRHandler hdr
        HEIFHandler heif
        QJpegXLHandler jxl
        JXRHandler jxr
        ..."

echo "$HANDLER_TYPES" | while read class format; do
  fuzz_target_name=kimgio_${format}_fuzzer
  ...
  $CXX $CXXFLAGS -fPIC -DHANDLER=$class -std=c++17 $SRC/kimgio_fuzzer.cc \
      $SRC/kimageformats/src/imageformats/$format.cpp \
      $SRC/kimageformats/src/imageformats/scanlineconverter.cpp ...
done
```

旧列表里**没有 `JP2Handler jp2`**，所以根本不会生成 `kimgio_jp2_fuzzer`。

### 3. 为什么 harness 出问题了

库侧的 `JP2Handler` 已经存在，但 fuzz 侧的入口是“按名单生成”的：

- `build.sh` 不生成 JP2 目标 → 没有任何 fuzzer 会 `new JP2Handler()`；
- 因此 `jp2.cpp` 里的 `canRead()`、`read()`、OpenJPEG 调用链在新库上**结构性不可达**；
- 种子语料即使是合法 `.jp2`，也没有目标去喂它。

`label.json` 里的 `gap.lines`（变更后 `jp2.cpp` 的行号）在复验中的命中次数：

| 缺口行 | 代码 | 原目标集（fuzz_M） | 修复后（with_fix） |
|---|---|---|---|
| `jp2.cpp:221` | `if (!opj_read_header(...))` | 0 | 1 |
| `jp2.cpp:294` | `if (!opj_decode(...))` | 0 | 1 |
| `jp2.cpp:706` | `bool JP2Handler::canRead(QIODevice *device)` | 0 | 1 |
| `jp2.cpp:721` | `bool JP2Handler::read(QImage *image)` | 0 | 1 |

（本轮用 1 个 seed `testcard_rgba.jp2` 做确定性回放；每格是该行在这一次回放中的命中次数。修复后 `canRead=1 read=1`，解出 256×256。）

**边界**：本轮没有完整构建 Qt6 版的 `kimgio_jp2_fuzzer`，覆盖率来自最小 `JP2Handler` driver（直接 `canRead()`/`read()`）的 gcov 结果；结论“旧目标集 0/4、修复后 4/4”不受影响。

### 4. 怎么修（`_evidence/ST-03_input_format_kimageformats_jp2_c97ee00f5e8c/fix.diff`）

H 做了三处配套修改：① 在 `HANDLER_TYPES` 里加 `JP2Handler jp2`；② 在通用驱动的 include 列表里加 `jp2_p.h`；③ 在超长链接行里补 OpenJPEG 的头文件搜索路径。

```diff
diff --git a/projects/kimageformats/build.sh b/projects/kimageformats/build.sh
--- a/projects/kimageformats/build.sh
+++ b/projects/kimageformats/build.sh
@@ -172,6 +172,7 @@ HANDLER_TYPES="ANIHandler ani
         EXRHandler exr
         HDRHandler hdr
         HEIFHandler heif
+        JP2Handler jp2
         QJpegXLHandler jxl
         JXRHandler jxr
@@ -196,7 +197,7 @@ echo "$HANDLER_TYPES" | while read class format; do
   ...
-  $CXX $CXXFLAGS ... -I /usr/local/include/OpenEXR/ -I /usr/local/include/KF6/KArchive/ -I /usr/local/include/Imath ...
+  $CXX $CXXFLAGS ... -I /usr/local/include/OpenEXR/ -I /usr/local/include/KF6/KArchive/ -I /usr/local/include/openjpeg-2.5 -I /usr/local/include/Imath ...
```
（超长链接行有节选，实质变化就是补 `-I /usr/local/include/openjpeg-2.5`。）

```diff
diff --git a/projects/kimageformats/kimgio_fuzzer.cc b/projects/kimageformats/kimgio_fuzzer.cc
--- a/projects/kimageformats/kimgio_fuzzer.cc
+++ b/projects/kimageformats/kimgio_fuzzer.cc
@@ -34,6 +34,7 @@
 #include "exr_p.h"
 #include "hdr_p.h"
 #include "heif_p.h"
+#include "jp2_p.h"
 #include "jxl_p.h"
```

### 5. 为什么是这个标签

- **阳性**：不改 `build.sh`，新解析器没有任何 fuzz 目标，`jp2.cpp` 的核心路径始终 0 覆盖。
- **隐式**：其它 per-format 目标照常构建，编译/运行都不报错，只能靠覆盖率发现。
- **本次引入**：缺口行是 M 新增的代码，M^1 中不存在（`applies_to_parent=false`）。
- **input_format**：缺的是“新输入格式的 fuzz 入口/目标”——库新增了 `.jp2` 解析能力，但 harness 的目标名单没有跟上。
