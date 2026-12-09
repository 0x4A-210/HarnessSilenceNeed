# REAL-36（原 WZ-19） · cairo · silent / preexisting / configuration

## 一句话

Fuzz Introspector 构建 cairo 时，OSS-Fuzz 注入的 `-fuse-ld=gold` 被 meson 拒绝 → 分析流水线在
`meson setup` 就死了；但 libfuzzer/afl/honggfuzz 三条构建全绿，**没有任何告警**。
从 2025-02 到 2026-09，坏了 13 个月。

## 事实链

| 项 | 值 |
| --- | --- |
| M | `b1bf71663dda5f3c90f2f017b665ed157b721e25`（2026-06-25，"Check for end of charstring when decoding an integer"，`src/cairo-type1-subset.c`） |
| H | `7ef4b3f3546ddc107eb417c17abded775a1b0106`（#16082，2026-09-07） |
| patch_id | `0c654a4c680907e85e747182fd9b4562a5f5a367` |

## 两条 blocker

### 1. `-fuse-ld=gold` 与 meson 不兼容 → introspector 构建失败

H^1 的 `build.sh` 直接拿 `$CFLAGS` / `$CXXFLAGS` 调 meson，全文 **`introspector` 出现 0 次**。

OSS-Fuzz 给 introspector 构建注入的 CFLAGS 里带 `-fuse-ld=gold`（为了 LTO 阶段的链接速度），
而 meson 不接受这个 flag 从 CFLAGS 走（`mesonbuild/meson#6377`）。于是：

- `SANITIZER=address/undefined` + libfuzzer/afl/honggfuzz → **正常**
- `SANITIZER=introspector` → meson setup 失败

CI 只看得到前者。H 的提交说明原文：

> Fuzz introspector builds of cairo were **broken since Feb. 2025**, presumably due to an
> incompatibility with the meson build system.

### 2. 依赖代码稀释覆盖率

H^1 的 `build.sh` 把 glib、freetype2 当源码内联编译进同一批静态库：

```bash
pushd $SRC/glib/
meson setup --prefix=$PREFIX ... 
ninja install
popd
pushd $SRC/freetype2
./configure --prefix="$PREFIX" --disable-shared
make install
```

Introspector 会把这些依赖也算进覆盖率与可达性——报告里的数字看着正常，反映的却不是 cairo。
H 的第二项改动就是隔离它们：

```bash
RUN mkdir /deps && cd cairo && meson subprojects foreach ... --prefix=/deps
RUN rm -rf cairo/subprojects/*
```

```bash
export FUZZ_INTROSPECTOR_CONFIG=$SRC/fuzz_introspector_exclusion.config
cat > $FUZZ_INTROSPECTOR_CONFIG <<EOF
FILES_TO_AVOID
subprojects
EOF
```

## H 的修复

```bash
if [[ "$SANITIZER" == introspector ]]; then
    # -fuse-ld=gold can't be passed via CFLAGS/CXXFLAGS/LDFLAGS due to
    # https://github.com/mesonbuild/meson/issues/6377
    MESON_CFLAGS="${CFLAGS//-fuse-ld=gold/ }"
    MESON_CXXFLAGS="${CXXFLAGS//-fuse-ld=gold/ }"
    MESON_OPTIONS="-Db_lto=true"
fi
```

（`introspector` 在 H 版 build.sh 里出现 5 次，在 H^1 里 0 次。）

## 为什么记 silent

构建确实失败了，日志也写了——但那段日志只存在于 introspector 那条流水线。
普通 fuzz 构建全绿、fuzz 持续跑、告警一条也没有，**13 个月无人发现**。

这正是本数据集里 silent 的定义特征：信号存在，但没有到达任何人的视野。

第二条（依赖稀释）更彻底——构建能过、报告能出、数字看着还挺好，只是测的不是 cairo。

## 为什么记 configuration 而不是 mix

两条 blocker 都是构建配置层面的，没有跨类，所以 `degradation_type=configuration`。
（若是「一处配置 + 一处 API 用法」才会记 mix，参照 WZ-15/WZ-31 的口径。）

## 未做

没有本地跑 introspector 构建（需要 OSS-Fuzz 的 introspector 镜像和 `SANITIZER=introspector`）。
证据来自 H 的提交说明、H 与 H^1 两份构建脚本的逐行对照，以及 meson#6377 这个上游已知行为。
