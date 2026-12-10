# SN-09 — vulkan-loader @ 8b7e61830860

- label: **positive** / explicit / type `input_format` / introduced_by_this_change = false
- gt_source: `historical_fix`
- M: `8b7e618308605235f61d78fa47a3785190440467`
- M^1: `f61591c3b3bcb65fe3dd084c285e72eaa3249bb1`
- H: `25419c6a45dcdd87ea6be08676c10a2a6b15e884`
- harness rev: `b5e3db306cd2dd8101753a9b97fb1a32bf2dda78`
- source: `input/source/` = 277 files; `change.diff` = M^1→M
- harness target: `instance_enumerate_fuzzer`

## 退化原因

vulkan-loader 旧 fuzzer 用未初始化 count 和单元素栈缓冲枚举扩展，越界/未初始化（非本次）

## 证据

- H 25419c6a4 'Fix uninitialized memory' initializes pPropertyCount=0 and allocates a VkExtensionProperties array
- H^1 uses an uninitialized count and a single struct as the output array
- Harness-internal bug, independent of M

## 链接

- M: https://github.com/KhronosGroup/Vulkan-Loader/commit/8b7e618308605235f61d78fa47a3785190440467
- H: https://github.com/google/oss-fuzz/commit/25419c6a45dcdd87ea6be08676c10a2a6b15e884

## 说明

- `input/harness/oss-fuzz/` 取自 OSS-Fuzz `b5e3db306cd2`。
- `verification/` 本轮为源码级核验，未做完整三格构建。
