# REAL-47（原 WZ-32） croaring · input_format · explicit · preexisting

`projects/croaring/croaring_fuzzer_cc.cc` 自 2023-02-27（PR #9794）接入起直接用 `fdp.ConsumeIntegral<uint32_t>()` 读取区间上下界喂给 `addRange`/`flip`，随后执行 `b_as_array.resize(b.cardinality())` 准备 `toUint32Array`。单张位图可跨越高达 `2^32` 个整数（导出数组需 16 GiB），无需任何库 bug 即触发显式 OOM。

## 三象限真实编译探针（WSL + clang++ 21 + ASan `max_allocation_size_mb=2048`）

| 组合 | 结果 | 输出摘要 |
| --- | --- | --- |
| `h(M^1) x lib(M^1)` (`11b1ddb3c4`) | `exit_code=134` | `requested allocation size 0x1fffffff8 exceeds maximum supported size of 0x80000000` |
| `h(M^1) x lib(M)` (`18bcee8a5b`) | `exit_code=134` | 同上（证实缺陷先于 M 存在，`preexisting`） |
| `h(H) x lib(M)` (`ab8a178e84`) | `exit_code=0` | `ConsumeIntegralInRange<uint32_t>(0, 10'000'000)` 后 Buffer A/B 均正常结束 |

证据级别：**A**（真实双版本 `libroaring.a` + `FuzzedDataProvider` 三象限实测，见 `verification/probe.log`）。
