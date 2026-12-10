# V3-141 — yara @ 1b2989eee3e8

- label: **positive** / explicit / type `configuration` / introduced_by_this_change = true
- change: [VirusTotal/yara@1b2989eee3e8](https://github.com/VirusTotal/yara/commit/1b2989eee3e8c3ecb223640b7694a722bc5808ef) — Merge Makefile.am into a single file (#1811) (2022-12-19)
- origin: upstream; route: historical_harness_fix; gt: historical_fix
- harness: oss ['projects/yara/build.sh'] (target `pe_fuzzer`)
- M^1 / H^1: [2dd6526f501c](https://github.com/VirusTotal/yara/commit/2dd6526f501c2f3c8282f8982eaee3898eaf951a) / [0eb5e001be63](https://github.com/google/oss-fuzz/commit/0eb5e001be631f31ec86d3ef03059ae4ccadc8ec)
- fix H: [google/oss-fuzz@35a9f36803ab](https://github.com/google/oss-fuzz/commit/35a9f36803ab3ebf19b19ce1f8f168c5b7be485c) (patch: `_evidence/ST-02_configuration_yara_1b2989eee3e8/fix.diff`，相对 `SixTypeDataset_submit/`)

## 理由

yara 的 M 把递归构建的 `libyara/Makefile.am` 合并进顶层 `Makefile.am`，静态库输出位置随之从 `libyara/.libs/` 移到 `./.libs/`。OSS-Fuzz 的 `build.sh` 仍链接旧路径，链接阶段找不到 `libyara.a`；H 只改 `build.sh` 的路径即恢复。属于本次引入的显式 configuration 退化。

## Rationale

yara M merges the recursive libyara/Makefile.am into the top-level Makefile.am, moving the static archive from libyara/.libs/ to ./.libs/. The OSS-Fuzz build.sh still links the old path, so linking fails; H only updates the path. Explicit configuration degradation introduced by M.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "fail",
  "h(fix) x lib(M)": "ok"
 },
 "explicit_signal": "link_failure",
 "fuzz": "1 PE seed replay per buildable combination; no crash",
 "verdict": "PASS"
}
```

## 讲解 

**libyara 的静态库换了位置**：阳性 · 显式 · 本次引入 · configuration

> yara 的 M 把递归构建的 `libyara/Makefile.am` 合并进顶层 `Makefile.am`，静态库输出位置随之从 `libyara/.libs/` 移到 `./.libs/`。OSS-Fuzz 的 `build.sh` 仍链接旧路径，链接阶段找不到 `libyara.a`。

### 1. 库改了什么（`input/change.diff`）

M 删除了子目录 `libyara/Makefile.am`，把库的构建规则整体搬进顶层 `Makefile.am`：不再用 `SUBDIRS = libyara` 递归构建，而是在顶层声明 `lib_LTLIBRARIES = libyara.la`。

```diff
diff --git a/Makefile.am b/Makefile.am
--- a/Makefile.am
+++ b/Makefile.am
@@ -30,12 +42,221 @@ if UB_SANITIZER
 AM_CFLAGS+=-fsanitize=undefined -fno-sanitize-recover=undefined
 endif
 
-# Build the library in the hand subdirectory first.
-SUBDIRS = libyara
-DIST_SUBDIRS = libyara
-
 ACLOCAL_AMFLAGS=-I m4
 
+lib_LTLIBRARIES = libyara.la
+
+libyara_la_CFLAGS = $(AM_CFLAGS) -I$(srcdir)/libyara
+libyara_la_LDFLAGS = -version-number $(ABI_VERSION)
+
+libyara_la_SOURCES = \
+	$(MODULES) \
+	libyara/grammar.y \
+	libyara/ahocorasick.c \
+	...
+
+yara_LDADD = libyara.la
```

同一提交还删除了整个子目录 Makefile：

```diff
diff --git a/libyara/Makefile.am b/libyara/Makefile.am
deleted file mode 100644
index ...
--- a/libyara/Makefile.am
+++ /dev/null
@@ -1,277 +0,0 @@
-...
```

构建规则从 `libyara/` 子目录移走后，libtool 把顶层 `libyara.la` 产出的静态归档放到**顶层**的 `./.libs/libyara.a`；原来那个 `libyara/.libs/libyara.a` 不再存在。

### 2. 原来的 harness（`input/harness/oss-fuzz/`）

`build.sh`（H^1，节选）

```bash
fuzzers=$(find $SRC/yara/tests/oss-fuzz/ -name "*.cc")
for f in $fuzzers; do
  fuzzer_name=$(basename -s ".cc" $f)
  echo "Building $fuzzer_name"
  $CXX $CXXFLAGS -std=c++11 -I. $f -o $OUT/$fuzzer_name \
    ./libyara/.libs/libyara.a \
    $LIB_FUZZING_ENGINE
  ...
done
```

第 30 行的链接对象写死为 `./libyara/.libs/libyara.a`。

### 3. 为什么 harness 出问题了

M 之后 `./libyara/.libs/libyara.a` 不存在（库归档移到了 `./.libs/libyara.a`），链接器报：

```text
/usr/bin/ld: cannot find <yara@M>/libyara/.libs/libyara.a: No such file or directory
```

`pe_fuzzer.cc` 本身完全不用改——它只调用 `yr_*` 公开 API；问题纯粹在**构建/链接配置**里写死的归档路径。三格构建矩阵：

| 组合 | 结果 |
|---|---|
| h(M^1) × lib(M^1) | ok |
| h(M^1) × lib(M) | **fail**（old archive path missing） |
| h(fix) × lib(M) | ok |

`label.json` 的 `explicit_signal` 是 `link_failure`。

### 4. 怎么修（`_evidence/ST-02_configuration_yara_1b2989eee3e8/fix.diff`）

H 只把链接路径从子目录改成顶层：

```diff
diff --git a/projects/yara/build.sh b/projects/yara/build.sh
index e19f16c37be8..8193cea368cc 100755
--- a/projects/yara/build.sh
+++ b/projects/yara/build.sh
@@ -27,7 +27,7 @@ for f in $fuzzers; do
   fuzzer_name=$(basename -s ".cc" $f)
   echo "Building $fuzzer_name"
   $CXX $CXXFLAGS -std=c++11 -I. $f -o $OUT/$fuzzer_name \
-    ./libyara/.libs/libyara.a \
+    ./.libs/libyara.a \
     $LIB_FUZZING_ENGINE
   if [ -d "$SRC/yara/tests/oss-fuzz/${fuzzer_name}_corpus" ]; then
```

### 5. 为什么是这个标签

- **阳性**：不改 `build.sh`，链接阶段就失败，fuzz target 产不出来。
- **显式**：链接失败，构建阶段即暴露，不需要跑 fuzz。
- **本次引入**：变更前 `libyara/.libs/libyara.a` 存在，同一份 `build.sh` 能构建成功；是 M 的构建布局调整让路径失效。
- **configuration**：缺口在**构建配置**——库的 `SUBDIRS`/`lib_LTLIBRARIES` 布局和 `build.sh` 的链接路径，不涉及函数签名或输入格式。
