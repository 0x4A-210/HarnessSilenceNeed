# V3-151 — openexr @ 0963ff1c4fcb

- label: **positive** / silent / type `state` / introduced_by_this_change = **false**
- change: [AcademySoftwareFoundation/openexr@0963ff1c4fcb](https://github.com/AcademySoftwareFoundation/openexr/commit/0963ff1c4fcb3e748a9386685622747bfef00eb1) — reduce size limit for scanline files; prevent large chunkoffset allocations (#824) (2020-08-28)
- origin: upstream; route: historical_harness_fix; gt: historical_fix
- harness: oss ['projects/openexr/openexr_scanlines_fuzzer.cc', 'projects/openexr/openexr_deepscanlines_fuzzer.cc', 'projects/openexr/openexr_deeptiles_fuzzer.cc'] (target `openexr_scanlines_fuzzer`)
- M^1 / H^1: [dae0c21b03dd](https://github.com/AcademySoftwareFoundation/openexr/commit/dae0c21b03ddef3f752a7ac9c4fa33b7033c9757) / [81a82c35abe4](https://github.com/google/oss-fuzz/commit/81a82c35abe4bf0e60bd563f5bfcff41d5d58091)
- fix H: [google/oss-fuzz@c341052c92ac](https://github.com/google/oss-fuzz/commit/c341052c92ace5e9ffc25382559a5b229f56baf7) (patch: `_evidence/ST-04_state_openexr_0963ff1c4fcb/fix.diff`，相对 `SixTypeDataset_submit/`)

## 理由

旧 harness 复用同一个 `StdISStream`：`readSingle()` 读完后流已到 EOF，`readMulti()` 的 `MultiPartInputFile` 构造失败，多 part 路径 0 覆盖。H 给两次读各建一个新流。M 只加了 chunk offset 表的越界检查，没有改变流位置语义，M^1 上同样存在该缺口，因此归因为**非本次引入**的 state 缺口。

## Rationale

The old harness reuses one StdISStream: readSingle() consumes it to EOF, so MultiPartInputFile in readMulti() sees no data and the multi-part path gets 0 coverage. H creates a fresh stream per read. M only adds a chunk-offset bounds check; it does not change stream-position semantics, and the same gap exists at M^1, so this is a non-introduced state gap.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok",
  "h(fix) x lib(M)": "ok"
 },
 "fuzz_M": "gap lines covered: 0/4, 0/4, 0/4 (3 seeds); crashes: 0",
 "with_fix": "gap lines covered: 4/4, 4/4, 4/4 (3 seeds); crashes: 0",
 "fuzz_M_parent": "gap lines covered: 0/4, 0/4, 0/4 (3 seeds); crashes: 0",
 "applies_to_parent": true,
 "verdict": "PASS"
}
```

## 讲解 

**一个流被两次读取复用，第二次读到 EOF**：阳性 · 隐式 · 非本次引入 · state

> 旧 harness 复用同一个 `StdISStream`：`readSingle()` 读完后流已到 EOF，`readMulti()` 的 `MultiPartInputFile` 构造失败，多 part 路径 0 覆盖。

### 1. 库改了什么（`input/change.diff`）

M 的主题是“限制 scanline 文件的尺寸、避免超大 chunk offset 表分配”。它给 `readChunkOffsetTables()` 加了一个越界检查：如果 chunk offset 表声称很大，就先 seek 到表尾读一个 `Int64` 探路，失败则抛异常，避免先分配巨量内存。

```diff
diff --git a/OpenEXR/IlmImf/ImfMultiPartInputFile.cpp b/OpenEXR/IlmImf/ImfMultiPartInputFile.cpp
--- a/OpenEXR/IlmImf/ImfMultiPartInputFile.cpp
+++ b/OpenEXR/IlmImf/ImfMultiPartInputFile.cpp
@@ -751,8 +753,28 @@ MultiPartInputFile::Data::readChunkOffsetTables(bool reconstructChunkOffsetTable
     for (size_t i = 0; i < parts.size(); i++)
     {
         int chunkOffsetTableSize = getChunkOffsetTableSize(parts[i]->header);
+
+        //
+        // avoid allocating excessive memory.
+        // If the chunktablesize claims to be large,
+        // check the file is big enough to contain the table before allocating memory.
+        // Attempt to read the last entry in the table.
+        //
+        if (chunkOffsetTableSize > gLargeChunkTableSize)
+        {
+            Int64 pos = is->tellg();
+            is->seekg(pos + (chunkOffsetTableSize-1)*sizeof(Int64));
+            Int64 temp;
+            OPENEXR_IMF_INTERNAL_NAMESPACE::Xdr::read <OPENEXR_IMF_INTERNAL_NAMESPACE::StreamIO> (*is, temp);
+            is->seekg(pos);
+        }
+
         parts[i]->chunkOffsets.resize(chunkOffsetTableSize);
```

关键在于：这次改动只是“在**当前流位置**附近做一次 seek/restore 探路”，**没有**改变“`MultiPartInputFile` 从流的当前位置开始读文件头”的语义。也就是说，M 的 diff 不是这个缺口的成因。

### 2. 原来的 harness（`input/harness/oss-fuzz/`）

`openexr_scanlines_fuzzer.cc`（H^1，节选）

```cpp
static void readSingle(IStream& is) {
  try {
    RgbaInputFile in(is);
    ...
  } catch (...) {
  }
}

static void readMulti(IStream& is) {
  MultiPartInputFile *file;
  try {
    file = new MultiPartInputFile(is);
  } catch (...) {
    return;
  }
  ...
}

extern "C" int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
  const std::string s(reinterpret_cast<const char*>(data), size);
  StdISStream is;
  is.str(s);

  readSingle(is);
  readMulti(is);
  return 0;
}
```

两次读共用**同一个** `StdISStream is`。

### 3. 为什么 harness 出问题了

`readSingle(is)` 里构造 `RgbaInputFile in(is)` 会把整段数据读完，流位置停在末尾。紧接着 `readMulti(is)` 用同一个流构造 `MultiPartInputFile`：

- 构造函数先执行 `readMagicNumberAndVersionField(*_data->is, ...)`（`ImfMultiPartInputFile.cpp:304`，从**当前流位置**开始读）；
- 流已在 EOF，读不到数据，构造函数抛异常；
- `readMulti()` 的 `try/catch` 静默返回，后面的 `parts()`/`InputPart` 全部不执行。

于是多 part 路径的关键行 0 覆盖：

| 缺口行 | 代码 | 原 harness × lib(M) | 修复后 × lib(M) | 原 harness × lib(M^1) |
|---|---|---|---|---|
| `ImfMultiPartInputFile.cpp:306` | `bool multipart = isMultiPart(_data->version);` | 0 / 0 / 0 | 1 / 1 / 1 | 0 / 0 / 0 |
| `ImfMultiPartInputFile.cpp:321` | `header.readFrom(*_data->is, _data->version);` | 0 / 0 / 0 | 1 / 1 / 1 | 0 / 0 / 0 |
| `ImfMultiPartInputFile.cpp:327` | `if (header.readsNothing())` | 0 / 0 / 0 | 1 / 1 / 1 | 0 / 0 / 0 |
| `ImfMultiPartInputFile.cpp:333` | `_data->_headers.push_back(header);` | 0 / 0 / 0 | 1 / 1 / 1 | 0 / 0 / 0 |

（每格是 3 个 seed `comp_zip.exr` / `comp_piz.exr` / `comp_rle.exr` 的确定性回放命中次数，用斜杠分开。）

**归因**：同一份单流 harness 在 **M^1** 上也是 0/4（`fuzz_M_parent`），说明缺口不是 M 引入的；`applies_to_parent=true`。M 只是改了同一文件里的越界检查，不改变“流从当前位置读”的契约。

### 4. 怎么修（`_evidence/ST-04_state_openexr_0963ff1c4fcb/fix.diff`）

H 给 `readSingle()` 和 `readMulti()` 各建一个全新的 `StdISStream`，两次读互不影响：

```diff
diff --git a/projects/openexr/openexr_scanlines_fuzzer.cc b/projects/openexr/openexr_scanlines_fuzzer.cc
--- a/projects/openexr/openexr_scanlines_fuzzer.cc
+++ b/projects/openexr/openexr_scanlines_fuzzer.cc
@@ -97,10 +97,15 @@ static void readMulti(IStream& is) {
 
 extern "C" int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
   const std::string s(reinterpret_cast<const char*>(data), size);
-  StdISStream is;
-  is.str(s);
-
-  readSingle(is);
-  readMulti(is);
+  {
+    StdISStream is;
+    is.str(s);
+    readSingle(is);
+  }
+  {
+    StdISStream is;
+    is.str(s);
+    readMulti(is);
+  }
   return 0;
 }
```

同一个 H 还对 `openexr_deepscanlines_fuzzer.cc` 和 `openexr_deeptiles_fuzzer.cc` 做了同样的“每次读一个新流”修改。

### 5. 为什么是这个标签

- **阳性**：不改 harness，多 part 解析路径在当前输入下永远测不到。
- **隐式**：编译、链接、运行都正常，没有崩溃，只能通过覆盖率发现。
- **非本次引入**：`h(M^1) × lib(M^1)` 也是 0/4；缺口是 harness 自身的状态复用问题，M 的 diff 没有改变流位置语义。
- **state**：问题出在**跨调用复用的流对象**——上一次读取留下的 EOF 状态影响了下一次读取。
