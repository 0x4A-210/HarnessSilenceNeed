# REAL-39（原 WZ-23） · xpdf / silent · preexisting · lifecycle

## 一句话

`fuzz_JBIG2` 把 `Object currentObj` 的释放写在 `for` 循环**外面**，每轮泄漏 objNums−1 个对象；
同目录的 `fuzz_JBIG2.options` 写着 `detect_leaks=0`，把泄漏检测关掉了 —— 于是这个缺陷潜伏了四年三个月。

## 缺陷本体

`projects/xpdf/fuzz_JBIG2.cc`（H^1 = `57b1f97`）：

```c
Object currentObj;
for (int i = 0; i < objNums; ++i)
{
    if (xref->fetch(i, 0, &currentObj)->isStream())
    {
        currentObj.getStream()->reset();
    }
}
currentObj.free();          // ← 在循环外，只释放最后一次 fetch 的对象
```

`xref->fetch(i, 0, &currentObj)` 每轮把 `currentObj` 覆盖成新对象，前一次持有的引用就此丢失。
`free()` 只执行一次，所以 `objNums - 1` 个对象（含 `MemStream` 与 JBIG2 解码上下文）全部泄漏。

## 为什么是 silent

`projects/xpdf/fuzz_JBIG2.options` 全文只有两行：

```
[libfuzzer]
detect_leaks=0
```

libFuzzer 读到它就不启用 LSan。因此这个 target 的泄漏**在任何时候都不会产生报告**：
覆盖率不降、corpus 正常增长、进程退出码 0 —— OSS-Fuzz 的三类告警源一个都不触发。

`fuzz_JBIG2.options` 是 `87129f6972`（2022-04-12，「Setting leak options for JBIG2 fuzzer」）加的。
**这个提交本身就是证据**：泄漏确实被 LSan 报过、当时挡不住，才只能把检测关掉。

## 为什么是 preexisting

`fuzz_JBIG2.cc` 的全部提交历史只有两条：

| 提交 | 日期 | 内容 |
| --- | --- | --- |
| `1414080bf7` | 2022-04-07 | 「Separate JBIG2 fuzzer」新增该文件，`free()` 就在循环外 |
| `1062c74757` | 2026-07-14 | 「Fix memory leak」把 `free()` 移进循环（+1/−1） |

中间四年三个月没有任何提交碰过它。缺陷行在引入点与 H^1 逐字相同，与 xpdf 的任何版本都无关。

## 为什么不是 explicit

通常的泄漏样本（WZ-03 apache-httpd、WZ-04 vulkan-loader）是 **LSan 直接报出来**的，属显式信号。
这一条恰好相反：检测被关掉，只能靠人工审计发现。H 的提交正文写着
「Objects should be freed as often as they are created.」，并注明经 Xpdf 作者
Derek B. Noonburg 讨论认可 —— 是一次主动审计，不是告警驱动。

## 口径说明：为什么 `change_origin` 是 `no_upstream_vcs`

`projects/xpdf/build.sh` 的源码来源是：

```bash
wget https://dl.xpdfreader.com/xpdf-latest.tar.gz
```

**滚动 tarball，没有 git 仓库**。GitHub 上的 `jhcloos/xpdf`、`tmyroadctfig/xpdf` 都是第三方 fork，
不能当作官方上游。因此：

- `strict_git.M` = `null`，改记 `upstream_artifact: "xpdf-latest.tar.gz"`；
- `input/change.diff` 放的是**引入 harness 的那次提交**（`1414080bf7`）的 diff，`change_kind` 标为
  `harness_introduced` —— 对 preexisting 样本来说，"这次变更"就是缺陷被写进仓库的那一次；
- `change_origin` = `no_upstream_vcs`，不冒充"库侧变更"。

这是本数据集里唯一一个 `gt_source=oss_fuzz_fix` 但 M 为空的样本。如果将来找到 xpdf 的官方 git 镜像，
应把 M 补成该镜像上 H 之前的最后一个提交，并把 `change_origin` 改回 `real`。

## 与已有样本的关系

| 样本 | 类型 | 信号 | 机制 |
| --- | --- | --- | --- |
| WZ-03 apache-httpd | explicit / preexisting / lifecycle | LSan 报 | 每轮建 APR 池不销毁 |
| WZ-04 vulkan-loader | explicit / preexisting / lifecycle | LSan 报 | cJSON 树用 `free()` 而非 `cJSON_Delete` |
| WZ-07 libpng | silent / preexisting / state | 无告警 | harness 仅消费极短输入，目标分支长期不可达 |
| **WZ-23 xpdf** | **silent / preexisting / lifecycle** | **无告警（检测被关）** | **循环外 free，每轮泄漏** |

WZ-23 补上了「资源生命周期」与「静默」两个维度的交叉点：泄漏真实存在，但因为检测被主动关闭，
它既不像 WZ-03/04 那样报错，也不像状态/输入受限样本（如 WZ-07）那样能从覆盖率直接看出来。

## 复现要点

1. 取 `57b1f970619f746f48baf46dcd749875132bf809`（H^1）下的
   `projects/xpdf/{fuzz_JBIG2.cc,fuzz_JBIG2.options,build.sh}`；
2. 在 OSS-Fuzz 容器里把 `fuzz_JBIG2.options` 的 `detect_leaks=0` 去掉，跑任意一个含多个间接对象的
   JBIG2 样本，LSan 会在第一轮结束时报出 `objNums-1` 条泄漏；
3. 把 `currentObj.free();` 移进 for 循环后再跑，报告消失。

第 2 步就是"silent 转 explicit"的开关：同一份 harness，只差一行 options。

## 证据清单

- `input/harness/oss-fuzz/fuzz_JBIG2.cc` —— H^1 版 harness，缺陷行在第 74-82 行
- `input/harness/oss-fuzz/fuzz_JBIG2.options` —— `detect_leaks=0`（27 字节）
- `input/change.diff` —— `1414080bf7` 引入 harness 的 diff（缺陷随文件一起进来）
- `verification/harness_fix.diff` —— `1062c74757` 的完整修复（+1/−1）
- `label.json` → `verification.silent_signal` 与 `checks` —— 六项判据
