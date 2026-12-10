# SN-17 — libssh @ e6cd6c82cb5f

- label: **positive** / silent / type `lifecycle` / introduced_by_this_change = true
- gt_source: `counterfactual_fix`
- M: `e6cd6c82cb5fae5dea9c70f063f66551afe200b9`
- M^1: `71d39adb355057dd3f21feb8d9e52738ba224aec`
- H: `—`
- harness rev: `a674a6fac302d829b86829a2909be3bb61cf8eaf`
- source: `input/source/` = 636 files; `change.diff` = M^1→M
- harness target: `ssh_server_fuzzer`

## 退化原因

libssh M 在 free channel 时丢弃排队请求；旧 ssh_server_fuzzer 不构造“排队后释放”的路径，新的销毁逻辑测不到（本次）

## 证据

- M e6cd6c82 adds channel queued-request drop to channel free
- tests/fuzz/ssh_server_fuzzer.c does not queue-then-free a channel
- counterfactual fix: queue a request and ssh_channel_free

## 链接

- M: https://github.com/libssh/libssh-mirror/commit/e6cd6c82cb5fae5dea9c70f063f66551afe200b9
- H: (counterfactual)

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `a674a6fac302`，另含构建使用的上游 in-tree fuzzer。
- `verification/` 本轮为源码级核验，未做完整三格构建。
