# SN-18 — libusb @ 0e8f3997bd7b

- label: **positive** / explicit / type `lifecycle` / introduced_by_this_change = True
- M: `0e8f3997bd7b11390e9ec7b7de7eb31f403c1c83`  (core: Optimize the memory layout of the transfer structure)
- M^1: `136346391677455b9259e446c8445e7fbb1ad36e`
- H: `c1b71d930486145072710a62b7756e8de4255e03` (OSS-Fuzz harness fix)
- H^1: `628264df27f53cc60fcb27406a2da05d2197c025` (old harness revision)
- source: `input/source/` = 147 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/libusb/libusb_fuzzer.cc`, `projects/libusb/build.sh` (target `libusb_fuzzer`)

## 理由
libusb M（Optimize the memory layout of the transfer structure）改变了 usbi_transfer（挂在 libusb_transfer 前的私有结构）的布局与所有权。OSS-Fuzz 旧 libusb_fuzzer.cc 只 libusb_alloc_transfer + fill_control_setup，从未提交 transfer 或触发回调，就直接 libusb_free_transfer()；在新布局下 free 路径看到未初始化的 lock/引用计数而报错/abort。H（c1b71d930，2021-08-20）注释明确指出调用 libusb_free_transfer 会产生 false positive，改为销毁 itransfer->lock 并手工释放 backend 私有区。M^1 的布局允许旧 free 路径，故 introduced=true。属于显式 lifecycle 退化。

## Rationale
libusb M ('Optimize the memory layout of the transfer structure') changes the layout/ownership of usbi_transfer (the private header preceding libusb_transfer). The old OSS-Fuzz libusb_fuzzer.cc only allocates a transfer and fills a control setup, never submits it or runs callbacks, then calls libusb_free_transfer(); under the new layout the free path sees an uninitialized lock/refcount and errors/aborts (the H comment says it 'will trigger false positive errors'). H (c1b71d930, 2021-08-20) destroys itransfer->lock and frees the backend-private prefix manually. M^1's layout permits the old free path, hence introduced=true. Explicit lifecycle degradation.

## 证据
- M 0e8f399 changes the usbi_transfer/transfer private layout
- H^1 libusb_fuzzer.cc: libusb_alloc_transfer + libusb_fill_control_setup + libusb_free_transfer with no submission
- H c1b71d930 comment: 'We cannot call libusb_free_transfer as no callbacks has occurred. Calling libusb_free_transfer without this will trigger false positive errors.'
- H manually destroys itransfer->lock and frees PTR_ALIGN(usbi_backend.transfer_priv_size) bytes

