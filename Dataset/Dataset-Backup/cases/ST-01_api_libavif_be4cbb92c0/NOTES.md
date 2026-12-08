# ST-01 — libavif @ be4cbb92c087

- label: **positive** / explicit / type `api` / introduced_by_this_change = true
- change: [AOMediaCodec/libavif@be4cbb92c087](https://github.com/AOMediaCodec/libavif/commit/be4cbb92c087349bdd0df35bd202a711e29f988d) — avifIO reader API (2020-09-21)
- origin: upstream; route: historical_harness_fix; gt: historical_fix
- harness: oss ['projects/libavif/avif_decode_fuzzer.cc'] (target `avif_decode_fuzzer`)
- M^1 / H^1: [1d32f88ab33e](https://github.com/AOMediaCodec/libavif/commit/1d32f88ab33e04b74f4e978bf30f0184d3a96011) / [3ccc0291d697](https://github.com/google/oss-fuzz/commit/3ccc0291d697eabe038b7a719808ae4f0d15add7)
- fix H: [google/oss-fuzz@128e2f3b4991](https://github.com/google/oss-fuzz/commit/128e2f3b4991a57dfc20b3b7f687635b927b699b) (patch: `_evidence/ST-01_api_libavif_be4cbb92c0/fix.diff`，相对 `SixTypeDataset_submit/`)

## 理由

libavif 在 M 中把内存输入从 `avifDecoderParse()` 拆成 `avifDecoderSetIOMemory()` + `avifDecoderParse()`。OSS-Fuzz 旧 harness 仍按旧签名传 `&raw`，h(M^1) × lib(M) 编译失败；H 按新 API 拆成两次调用后恢复。属于本次引入的显式 api 退化。

## Rationale

libavif M moves the memory input out of avifDecoderParse(): callers now call avifDecoderSetIOMemory() then avifDecoderParse(). The OSS-Fuzz harness still passes &raw, so h(M^1) x lib(M) fails to compile; H splits the call and restores the build. Explicit api degradation introduced by M.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "fail",
  "h(fix) x lib(M)": "ok"
 },
 "explicit_signal": "compile_failure",
 "fuzz": "1 seed replay per buildable combination; no crash",
 "verdict": "PASS"
}
```

## 讲解 

**avifDecoderParse() 不再接收输入参数**：阳性 · 显式 · 本次引入 · api

> libavif 在 M 中把内存输入从 `avifDecoderParse()` 拆成 `avifDecoderSetIOMemory()` + `avifDecoderParse()`。旧 harness 仍按旧签名传 `&raw`，编译失败。

### 1. 库改了什么（`input/change.diff`）

M 引入了 `avifIO` 读取抽象：解析器不再直接接收一块 `avifROData`，而是先用 `avifDecoderSetIO*()` 把数据源挂到 decoder 上，再调用**无参数**的 `avifDecoderParse()`。公开头文件里的原型随之改变：

```diff
diff --git a/include/avif/avif.h b/include/avif/avif.h
@@ -624,7 +699,11 @@ avifResult avifDecoderRead(avifDecoder * decoder, avifImage * image, const avifR
 // items in a file containing both, but switch between sources without having to
 // Parse again. Normally AVIF_DECODER_SOURCE_AUTO is enough for the common path.
 avifResult avifDecoderSetSource(avifDecoder * decoder, avifDecoderSource source);
-avifResult avifDecoderParse(avifDecoder * decoder, const avifROData * input);
+avifResult avifDecoderSetIO(avifDecoder * decoder, avifIO * io);
+avifResult avifDecoderSetIOMemory(avifDecoder * decoder, const avifROData * rawInput);
+avifResult avifDecoderSetIOFilePtr(avifDecoder * decoder, FILE * f, avifBool closeOnDestroy);
+avifResult avifDecoderSetIOFile(avifDecoder * decoder, const char * filename);
+avifResult avifDecoderParse(avifDecoder * decoder);
 avifResult avifDecoderNextImage(avifDecoder * decoder);
 avifResult avifDecoderNthImage(avifDecoder * decoder, uint32_t frameIndex);
 avifResult avifDecoderReset(avifDecoder * decoder);
```

实现侧，`avifDecoderParse()` 从“接收输入并解析”变成“解析已设置好的 IO”，原来的 `rawInput` 参数和 shallow copy 被删掉：

```diff
diff --git a/src/avif.c b/src/avif.c
-avifResult avifDecoderParse(avifDecoder * decoder, const avifROData * rawInput)
+avifResult avifDecoderParse(avifDecoder * decoder)
 {
+    if (!decoder->io || !decoder->io->read) {
+        return AVIF_RESULT_NO_IO;
+    }
+
     // Cleanup anything lingering in the decoder
     avifDecoderCleanup(decoder);
@@
-    // Shallow copy, on purpose
-    memcpy(&decoder->data->rawInput, rawInput, sizeof(avifROData));
-
-    if (!avifParse(decoder->data, decoder->data->rawInput.data, decoder->data->rawInput.size)) {
-        return AVIF_RESULT_BMFF_PARSE_FAILED;
+    avifResult parseResult = avifParse(decoder);
+    if (parseResult != AVIF_RESULT_OK) {
+        return parseResult;
     }
```

### 2. 原来的 harness（`input/harness/oss-fuzz/`）

`avif_decode_fuzzer.cc`（H^1，节选）

```cpp
  avifROData raw;
  raw.data = Data;
  raw.size = Size;

  avifDecoder *decoder = avifDecoderCreate();
  avifResult result = avifDecoderParse(decoder, &raw);
  if (result == AVIF_RESULT_OK) {
    for (int loop = 0; loop < 2; ++loop) {
      while (avifDecoderNextImage(decoder) == AVIF_RESULT_OK) {
        ...
```

### 3. 为什么 harness 出问题了

harness 仍然按旧 API 写：

```c
avifResult result = avifDecoderParse(decoder, &raw);
```

M 之后 `avifDecoderParse` 只接受一个参数，编译器直接报错：

```text
old.cc:39:39: error: too many arguments to function 'avifResult avifDecoderParse(avifDecoder*)'
```

fuzz target 在**编译阶段**就生成不出来，不需要运行。三格构建矩阵：

| 组合 | 结果 |
|---|---|
| h(M^1) × lib(M^1) | ok |
| h(M^1) × lib(M) | **fail**（too many arguments） |
| h(fix) × lib(M) | ok |

`label.json` 的 `explicit_signal` 是 `compile_failure`。

### 4. 怎么修（`_evidence/ST-01_api_libavif_be4cbb92c0/fix.diff`）

H 把一次调用拆成“先设置内存 IO、再解析”：

```diff
diff --git a/projects/libavif/avif_decode_fuzzer.cc b/projects/libavif/avif_decode_fuzzer.cc
index 044382a12fb8..47c629e15c7b 100644
--- a/projects/libavif/avif_decode_fuzzer.cc
+++ b/projects/libavif/avif_decode_fuzzer.cc
@@ -36,7 +36,10 @@ extern "C" int LLVMFuzzerTestOneInput(const uint8_t *Data, size_t Size) {
   raw.size = Size;
 
   avifDecoder *decoder = avifDecoderCreate();
-  avifResult result = avifDecoderParse(decoder, &raw);
+  avifResult result = avifDecoderSetIOMemory(decoder, &raw);
+  if (result == AVIF_RESULT_OK) {
+    result = avifDecoderParse(decoder);
+  }
   if (result == AVIF_RESULT_OK) {
     for (int loop = 0; loop < 2; ++loop) {
       while (avifDecoderNextImage(decoder) == AVIF_RESULT_OK) {
```

### 5. 为什么是这个标签

- **阳性**：不改 harness，fuzz target 无法编译。
- **显式**：编译失败，问题在构建阶段就暴露，不需要跑 fuzz。
- **本次引入**：变更前同一份 harness 能正常编译、链接、运行；是 M 的 API 变更打破了它。
- **api**：harness 调用的公开函数 `avifDecoderParse` 的**签名**变了（从 2 参数变 1 参数，输入改由新函数设置）。
