# REAL-38（原 WZ-21） — opus：`fixed` 变体静默失去 16 位定点覆盖

- **格**：`silent / introduced / configuration`
- **项目**：opus（`https://gitlab.xiph.org/xiph/opus`）
- **M**：`ca1f8f2ff946d178a1785b4fc408075b717b5450`（2025-08-26，`Enable res24 by default`）
- **M^1**：`5d3f93fb5fc92cb765eeba1cd9b229498e22b285`
- **H**：无（oss-fuzz 的 build.sh 到 2026-11 快照仍未修）→ `gt_source=derived_from_upstream_diff`
- **harness**：`projects/opus/build.sh`（oss-fuzz 快照 `9c0f1229b74e908026991c9f7d9efbb1db75f5c3`）
- **证据级别**：B

## 一句话

oss-fuzz 用「传不传 `--enable-fixed-res24`」区分 `fixed` 与 `fixed_qext` 两个变体。M 把该开关的默认值翻成 yes 之后，`fixed` 静默变成 24 位内部精度，四个变体里再没有 16 位定点；构建成功、无 warning、configure 摘要逐字不变，fuzzer 侧完全无感。

## 机理

M 之前 `configure.ac` 是：

```m4
AC_ARG_ENABLE([fixed-res24],
	      [AS_HELP_STRING([--enable-fixed-res24], [...])],,
    [enable_fixed_res24=no])          # ← 默认关
```

M 只改了这一处第四参（`no` → `yes`），并顺手把 `tests/random_config.sh` 里的随机配置从
`--enable-fixed-res24` 换成 `--disable-fixed-res24`——上游靠这一行在自己的 CI 里保住 16 位构建。

oss-fuzz 的 `build.sh` 是这样分工的：

```bash
BUILDS=(floating fixed floating_qext fixed_qext)      # :20
...
    fixed)
      extra_args=" --enable-fixed-point --enable-check-asm"        # :40-42  不传位宽，靠默认值
      ;;
    fixed_qext)
      extra_args=" --enable-fixed-point --enable-check-asm --enable-fixed-res24 --enable-qext"  # :43-46
```

所以 M 之后：`fixed` 拿到的 `config.h` 变成 `#define ENABLE_RES24 1`，`fixed_qext` 那行变成冗余。
四个变体里 16 位定点没有承载者。

`ENABLE_RES24` 打开后实际变化（`celt/arch.h:149-174`）：

| | `ENABLE_RES24` 关（M^1 / 参考修复） | `ENABLE_RES24` 开（M 之后） |
| --- | --- | --- |
| `opus_res` | `opus_val16`（2 字节） | `opus_val32`（4 字节） |
| `RES_SHIFT` | 0 | 8 |
| `MAX_ENCODING_DEPTH` | 16 | 24 |
| `opus_encode(int16*)` | 零拷贝，直接进 `opus_encode_native(...,16,...)` | 先 `INT16TORES` 逐样本左移 8 位，再走 24 位管线 |
| `dc_reject`（`src/opus_encoder.c:465-470`） | `SATURATE(PSHR32(y,14-RES_SHIFT), 32767)` | 不饱和 |

`src/opus_encoder.c:2518` 与 `:2553`、`src/opus_decoder.c:849` 与 `:898` 是两组互斥入口：
16 位实现和 24 位实现同一时刻只有一组被编译。

## 为什么是 silent

1. **构建成功**，`make` 无相关 warning。
2. **configure 摘要里根本没有内部位宽这一行**（`configure.ac` 的 `AC_MSG_NOTICE` 段只有
   Floating point support / Fixed point debugging / Inline Assembly … 等）。
   两次实测的摘要段 diff **为空**（`verification/old_configure.log` vs `fixed_configure.log`）。
3. **fuzzer 侧行为不变**：`opus_encode` 两种配置下都返回正数，三帧长度都是 295/187/161，
   没有 abort、没有泄漏报告。唯一差别是码流字节不同，而 fuzz 目标只关心崩溃与覆盖率。
4. 连 `nm` 都不容易看出来：`silk_biquad_alt_stride1` 在库里仍然存在（`silk/LP_variable_cutoff.o`
   还在用），只有看 `opus_encoder.o` 的未定义符号才知道编码器那段调用没了。

## 证据链

| # | 证据 | 出处 |
| --- | --- | --- |
| 1 | M 的真实 diff：`configure.ac` 默认值翻转 + `tests/random_config.sh` | `input/change.diff`（`git format-patch -1 ca1f8f2`） |
| 2 | harness 的 `fixed` 变体不传位宽开关 | `input/harness/oss-fuzz/build.sh:40-42` |
| 3 | oss-fuzz 实际构建的是 `ossfuzz` 分支，该分支 `configure.ac` 已是 `enable_fixed_res24=yes` | `Dockerfile:20` + 分支文件核对 |
| 4 | 两次真实构建：`config.h:50` 分别是 `#define ENABLE_RES24 1` / `/* #undef ENABLE_RES24 */` | `verification/*_configure.log` |
| 5 | 两次 configure 摘要逐字相同 | `diff` 摘要段为空 |
| 6 | 探针 5 条断言：old 0/5、fixed 5/5 | `verification/probe.log` |
| 7 | `opus_encoder.o` 对 `silk_biquad_alt_stride1/2_c` 的未定义引用：old 0 条、fixed 1+1 条 | `verification/probe.log` |

## 探针

`verification/probe.c` 直接 `#include "config.h"`（被链接那份库自己的 config.h），所以
`ENABLE_RES24` / `FIXED_POINT` 与库严格一致，不靠命令行猜。输入是 3 帧 48 kHz 单声道满幅方波
（每 5 个采样翻转一次），逼 `dc_reject` 走到饱和/不饱和的分叉。

| # | 断言 | old（M 默认） | fixed（参考修复） |
| --- | --- | --- | --- |
| 1 | `MAX_ENCODING_DEPTH == 16` | MISS（24） | HIT |
| 2 | `sizeof(opus_res) == 2` | MISS（4） | HIT |
| 3 | `RES_SHIFT == 0` | MISS（8） | HIT |
| 4 | 三帧流哈希 == 16 位参考值 `dd63d1a1` | MISS（`61554d41`） | HIT |
| 5 | `opus_encoder.o` 引用 `silk_biquad_alt_stride1/2` | MISS（0 条） | HIT（2 条） |
| | **合计** | **0/5** | **5/5** |

注意第 4 条：两种配置下帧长完全相同（295/187/161），只有字节不同。这正是「同一 API、同一
调用序列、不同实现」的可观测形式——不是参数变了，是代码换了。

## 参考修复

`verification/harness_fix.diff`（自写，非上游）：

```diff
     fixed)
-      extra_args=" --enable-fixed-point --enable-check-asm"
+      # libopus 1.6+ defaults to --enable-fixed-res24, which compiles the
+      # 16-bit fixed-point paths out of the library. Keep this variant on the
+      # 16-bit resolution it was created for.
+      extra_args=" --enable-fixed-point --enable-check-asm --disable-fixed-res24"
```

不新增变体：24 位非 qext 的覆盖本来就由 `fixed_qext` 承担，`fixed` 恢复成它名字承诺的 16 位即可。

## 复现

```bash
# 源码树 = M 的完整树（本条用 jsDelivr 拉 xiph/opus@ca1f8f2 的 751 个文件重建）
SRC=/path/to/opus-at-ca1f8f2 bash verification/probe.sh
```

`probe.sh` 会建两棵树、分别 `autoreconf -isf && ./configure … && make -j8`，然后同一份
`probe.c` 链接两份 `libopus.a` 跑断言。约 2 分钟。

> 构建上有一个坑：`autogen.sh` 会先下载约 200 MB 的 DNN 模型（`dnn/download_model.sh`）。
> 本条的 probe.sh 直接调 `autoreconf -isf` 跳过它——DNN 的三个特性（`--enable-dred` /
> `--enable-osce` / `--enable-deep-plc`）默认都是 off，与 res24 无关。

## 没做什么

- 没在 OSS-Fuzz 容器里整包构建（需要 libFuzzer、`$LIB_FUZZING_ENGINE` 和 build.sh 的完整依赖），
  所以等级停在 **B**。
- 没跑 `-fprofile-instr-generate` 的行覆盖对照。若升 A：同一 corpus 跑前后两版，比较
  `src/opus_encoder.c` 中 `dc_reject` 与 `opus_encode` 的行命中数即可。
- 没验证长稳影响（16 位路径的 bug 在这段时间里是否真的漏过）——那需要翻 oss-fuzz 的历史 issue，
  当前网络拿不到。
