# SN-16 — dav1d @ a2dca5e757ec

- label: **positive** / silent / type `state` / introduced_by_this_change = true
- gt_source: `counterfactual_fix`
- M: `a2dca5e757ec15ec8d0fdb43eff64e937efd1208`
- M^1: `df3e7b9422d934e04efd4bf30a153e4930e48d2a`
- H: `—`
- harness rev: `a674a6fac302d829b86829a2909be3bb61cf8eaf`
- source: `input/source/` = 366 files; `change.diff` = M^1→M
- harness target: `dav1d_fuzzer`

## 退化原因

dav1d M 改了 thread_task 的延迟 reset 顺序；旧 dav1d_fuzzer 单帧、默认线程，新的状态顺序测不到（本次）

## 证据

- M a2dca5e7 changes thread_task delayed cur reset ordering
- dav1d_fuzzer uses default settings and one frame
- counterfactual fix: n_threads > 1 and a two-frame reset sequence

## 链接

- M: https://github.com/videolan/dav1d/commit/a2dca5e757ec15ec8d0fdb43eff64e937efd1208
- H: (counterfactual)

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `a674a6fac302`，另含构建使用的上游 in-tree fuzzer。
- `verification/` 本轮为源码级核验，未做完整三格构建。
