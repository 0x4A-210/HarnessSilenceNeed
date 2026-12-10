# V3-61 — nghttp2 @ 652e4c65d11c

- label: **positive** / silent / type `configuration` / introduced_by_this_change = true
- change: https://github.com/nghttp2/nghttp2/commit/652e4c65d11cd09a130ea1d9a02cf40909f33ae4 (Merge pull request #2997 from nghttp2/enforce-max-header-list-size)
- origin: real_commit, route: forward_scan, gt: static_analysis
- harness: intree ['fuzz/fuzz_target.cc'] (target `nghttp2_fuzzer`)

## 理由

现有 nghttp2_fuzzer 用 nghttp2_submit_settings 配置服务端会话，但只提交最大并发流数（fuzz/fuzz_target.cc:67–74）。库在创建会话时将本地接收的头字段列表上限初始化为 UINT32_MAX（lib/nghttp2_session.c:478），只有本地提交对应设置才会更新这一上限（7746–7750 行）。输入中的对端同名设置只写入 remote_settings（4675–4679 行）。本次提交新增按解码后头字段的累计大小执行本地上限并拒绝超限流的路径（3675–3700 行），因此缺口属于本次引入的隐式配置阳性。现有实验记录显示构建成功、固定回放无新增崩溃，且记录了默认值初始化和字段大小计算；这些记录无法验证设定较低本地上限时的拒绝分支。阳性结论来自父提交、当前库源码和 harness 调用路径的静态对照。

## Rationale

The server harness uses nghttp2_submit_settings with only NGHTTP2_SETTINGS_MAX_CONCURRENT_STREAMS (fuzz/fuzz_target.cc:67-74). The local receive limit starts at UINT32_MAX (lib/nghttp2_session.c:478) and changes through the local settings list (lines 7746-7750). A peer setting with the same identifier changes remote_settings (lines 4675-4679). The library commit introduces enforcement of the configured local limit against the accumulated decoded header size (lines 3675-3700). The current harness cannot select a lower local bound, so the change introduces a silent configuration gap. The existing build and replay records describe the default configuration. They show initialization and size accounting, with no evidence for rejection under a lower local limit. The positive classification is based on static comparison of the parent, the changed library, and the harness.

## 验证范围

原有构建矩阵的父提交和当前提交均构建成功。136 条固定语料回放没有报告新增崩溃。两处被测行命中分别为 137 次（会话默认上限初始化）和 1,597 次（解码字段大小计算）。原记录的 `patch_cov = 1.0` 只统计这两行。设定较低本地上限后的分支覆盖没有实验记录。
