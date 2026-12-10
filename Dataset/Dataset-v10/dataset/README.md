# Harness Degradation 数据集 v10

主集共 **192** 条样本，来自当前 `cases/` 目录中的真实 commit / 上游变更，没有构造数据。每条样本给出一次库变更和当时的 fuzz harness，任务是判断 harness 是否已经退化、需要更新。

schema 3.0 · 按当前 cases 实际状态更新于 2026-12-09

## 目录结构

```
dataset/
  cases/              192 条主集样本
    positive/<显隐>/<引入>/<类型>/<样本>/
    negative/<显隐>/<类型>/<样本>/
  extension/          7 条目，均不计入主集
  dataset.json        机器可读清单
  canonical_map.csv   项目 → 规范仓库、样本编号
  known_windows.csv   已知退化窗口
  review/             人工复核清单和记录
```

每条样本的目录名为 `<编号>_<项目>_<M 前 10 位>`，内容如下：

```
input/          评测时只给模型这部分和 case.json
  source/       变更之后的完整工作树
  harness/      harness 文件和构建脚本
  change.diff   M^1 → M 的 diff
case.json       任务描述，不含标签
label.json      标签、证据、中英文理由、验证结果
meta.json       上游地址、M / M^1 / H、OSS-Fuzz 修订、diff 统计
NOTES.md        人类可读说明
verification/   实验记录和修复 diff
```

## 术语

| 术语 | 含义 |
|---|---|
| M | 被研究的库变更 commit |
| M^1 | M 的第一个父提交，即变更之前的版本 |
| H | 维护者修复 harness 的 commit |
| 阳 / 阴 | harness 退化、需要更新 / 没有退化 |
| 显式（阳性） | 构建失败，或语料回放时出现 harness 相关的崩溃、断言、泄漏 |
| 隐式（阳性） | 能构建能运行，但缺口代码没有被覆盖 |
| 显式（阴性） | M 前后都能构建，语料回放没有新崩溃，改动行被固定语料覆盖 |
| 隐式（阴性） | 满足显式阴性的条件，且改动行被固定语料覆盖 |
| 本次 / 非本次 | 退化由 M 引入 / M^1 上已经存在（只用于阳性） |

| 类型 | 含义 |
|---|---|
| api | harness 调用的公开 API 的签名、语义变化，或新增必须调用的 API |
| configuration | 编译宏、运行时 flags / options、构建开关 |
| input_format | 可接受的输入格式、语法、编码、magic |
| state | 内部状态、全局变量、reset / 复用约定 |
| lifecycle | 初始化、销毁、创建顺序、所有权 |
| mix | 同时涉及上面至少两类 |

## 分布

阳性每格 4 条，阴性每格 8 条。主集 36 个格子均达到当前目录中的实际数量。

当前 `cases/` 中编号范围为 V3-01–V3-192，每个编号对应唯一一个目录，共 **192 个唯一编号**。（此前 haproxy、nghttp2 两条都被编为 V3-61、而 V3-176 空缺；现已将 haproxy 一条改编为 V3-176。）

| 类型 | 阳-显式-本次 | 阳-显式-非本次 | 阳-隐式-本次 | 阳-隐式-非本次 | 阴-显式 | 阴-隐式 | 合计 |
|---|---:|---:|---:|---:|---:|---:|---:|
| api | 4 | 4 | 4 | 4 | 8 | 8 | **32** |
| configuration | 4 | 4 | 4 | 4 | 8 | 8 | **32** |
| input_format | 4 | 4 | 4 | 4 | 8 | 8 | **32** |
| state | 4 | 4 | 4 | 4 | 8 | 8 | **32** |
| lifecycle | 4 | 4 | 4 | 4 | 8 | 8 | **32** |
| mix | 4 | 4 | 4 | 4 | 8 | 8 | **32** |
| **合计** | 24 | 24 | 24 | 24 | 48 | 48 | **192** |

| 维度 | 分布 |
|---|---|
| 标签 | 阳 96，阴 96 |
| 可见性 | 显式 96，隐式 96 |
| 阳性的引入方式 | 本次 48，非本次 48 |
| ground truth | counterfactual_fix 20, coupled_commit 2, experiment 96, historical_fix 24, maintainer_fix 20, oss_fuzz_fix 28, static_analysis 2 |
| 变更来源 | real 13, real_commit 148, real_commit_lib_hunks_only 4, real_github 1, upstream 26 |
| 项目 | binutils 1, binutils-gas 1, brotli 3, bzip2 1, c-ares 1, cairo 2, cjson 3, cmark 17, expat 6, flac 1, fmt 1, gdk-pixbuf 1, giflib 1, glslang 1, haproxy 3, inih 2, jansson 4, jbig2dec 2, jq 1, json-c 2, kimageformats 2, lcms 1, libarchive 1, libavif 1, libcbor 9, libevent 2, libexif 1, libjpeg-turbo 1, libmicrohttpd2 1, libplist 9, libpng 2, libraw 1, libspng 3, libucl 2, libxml2 10, libyaml 7, lz4 8, lzo 1, mbedtls 1, md4c 8, memcached 1, miniz 2, nghttp2 5, nginx 1, njs 1, nlohmann-json 2, ntpsec 2, openexr 1, openh264 1, opus 1, pcre2 13, postgresql 1, pugixml 2, quickjs 1, spdlog 1, speex 1, tidy-html5 1, tinyobjloader 1, tinyxml2 1, unbound 2, utf8proc 2, wabt 1, wasm3 4, xz 4, yara 1, zlib 6, zstd 8 |

## 样本一览

| 编号 | 目录 | 标签 | 可见性 | 引入 | 类型 | ground truth | M |
|---|---|---|---|---|---|---|---|
| V3-01 | V3-01_zlib_f8719f5ae5 | 阳 | 显式 | 本次 | api | maintainer_fix | [f8719f5ae5](https://github.com/madler/zlib/commit/f8719f5ae5acdc31d3794ddfea8ac963359de41e) (2018-12-26) |
| V3-02 | V3-02_c-ares_0bf721cdd7 | 阳 | 显式 | 本次 | configuration | maintainer_fix | [0bf721cdd7](https://github.com/c-ares/c-ares/commit/0bf721cdd7f64b893c4ad015c341de680617411b) (2020-09-09) |
| V3-03 | V3-03_jq_6ce3bdf382 | 阳 | 显式 | 非本次 | configuration | maintainer_fix | [6ce3bdf382](https://github.com/jqlang/jq/commit/6ce3bdf3829fc15030e084119535b059f4f09e74) (2025-02-06) |
| V3-04 | V3-04_json-c_9749b0cb66 | 阳 | 显式 | 非本次 | api | maintainer_fix | [9749b0cb66](https://github.com/json-c/json-c/commit/9749b0cb66b32ddac4bbbca28dd9009968722a9f) (2022-07-30) |
| V3-05 | V3-05_libucl_e83a16711e | 阳 | 显式 | 非本次 | lifecycle | maintainer_fix | [e83a16711e](https://github.com/vstakhov/libucl/commit/e83a16711eedc9ee2219748f9a427f94b1bb70a5) (2026-10-03) |
| V3-06 | V3-06_mbedtls_ae35830295 | 阳 | 显式 | 本次 | mix（api, lifecycle） | coupled_commit | [ae35830295](https://github.com/Mbed-TLS/mbedtls/commit/ae35830295073b6ea7f327e6e42ccdc41dda5ed1) (2021-06-18) |
| V3-07 | V3-07_lz4_d5ceafd411 | 阳 | 显式 | 非本次 | input_format | maintainer_fix | [d5ceafd411](https://github.com/lz4/lz4/commit/d5ceafd4118c88e2372b0ccb35f8352f25f172a1) (2019-09-21) |
| V3-08 | V3-08_unbound_8c751d48a2 | 阳 | 显式 | 非本次 | mix（api, configuration） | maintainer_fix | [8c751d48a2](https://github.com/NLnetLabs/unbound/commit/8c751d48a24b74e4ac0bbfd948d2b7e87dd87f6a) (2023-09-07) |
| V3-09 | V3-09_pcre2_32f03ad588 | 阳 | 隐式 | 本次 | configuration | counterfactual_fix | [32f03ad588](https://github.com/PCRE2Project/pcre2/commit/32f03ad588908bdf3365e6fe827465ec0a0cfcc8) (2024-10-02) |
| V3-10 | V3-10_libyaml_588eabff23 | 阳 | 隐式 | 非本次 | api | maintainer_fix | [588eabff23](https://github.com/yaml/libyaml/commit/588eabff23ba2292f537872bbea5b64bce1e1a21) (2024-05-06) |
| V3-11 | V3-11_utf8proc_9842b738ed | 阳 | 隐式 | 非本次 | input_format | maintainer_fix | [9842b738ed](https://github.com/JuliaStrings/utf8proc/commit/9842b738ed779aad54b5d12af950bec80f9d76a1) (2026-09-23) |
| V3-12 | V3-12_nlohmann-json_756b28c2b8 | 阳 | 隐式 | 非本次 | configuration | maintainer_fix | [756b28c2b8](https://github.com/nlohmann/json/commit/756b28c2b85d668c9e74e3fc3c4688039ebc2901) (2026-10-04) |
| V3-13 | V3-13_flac_9c83e6e434 | 阳 | 显式 | 非本次 | state | maintainer_fix | [9c83e6e434](https://github.com/xiph/flac/commit/9c83e6e434143afba6eee8550aa8dcc9160fccf7) (2023-03-11) |
| V3-14 | V3-14_xz_fe4d763d56 | 阳 | 隐式 | 非本次 | state | maintainer_fix | [fe4d763d56](https://github.com/tukaani-project/xz/commit/fe4d763d566a38ad61d4c5022520c25578a3a464) (2026-09-09) |
| V3-15 | V3-15_zstd_824f75ea7c | 阳 | 隐式 | 本次 | input_format | counterfactual_fix | [824f75ea7c](https://github.com/facebook/zstd/commit/824f75ea7c48a2db26693699a2178ecea84dfb7a) (2017-09-28) |
| V3-16 | V3-16_json-c_6eac6986c9 | 阳 | 隐式 | 本次 | state | counterfactual_fix | [6eac6986c9](https://github.com/json-c/json-c/commit/6eac6986c9a734b183e55a80e84fa67e58c637ff) (2020-06-27) |
| V3-17 | V3-17_libpng_397c7eea38 | 阳 | 隐式 | 非本次 | lifecycle | maintainer_fix | [397c7eea38](https://github.com/pnggroup/libpng/commit/397c7eea385c22b6033e0310badfadbd9f578422) (2017-09-19) |
| V3-18 | V3-18_libxml2_64ad272525 | 阳 | 隐式 | 本次 | lifecycle | maintainer_fix | [64ad272525](https://github.com/GNOME/libxml2/commit/64ad2725250f35e997c6a8df4e7d626bf7f29253) (2024-06-12) |
| V3-19 | V3-19_libxml2_7c91385040 | 阴 | 显式 | — | mix（api, lifecycle） | experiment | [7c91385040](https://github.com/GNOME/libxml2/commit/7c91385040ffab197f92135f7240e4d86b8f0cbb) (2025-06-23) |
| V3-20 | V3-20_pugixml_71418cc5c9 | 阴 | 显式 | — | api | experiment | [71418cc5c9](https://github.com/zeux/pugixml/commit/71418cc5c971346e009e2d76084cb569ced3add9) (2026-06-13) |
| V3-21 | V3-21_jansson_fa27c14fea | 阴 | 显式 | — | api | experiment | [fa27c14fea](https://github.com/akheron/jansson/commit/fa27c14fea399c3bfdef663d1d4c3e2300b15bdb) (2026-06-30) |
| V3-22 | V3-22_cjson_542fb0eadd | 阴 | 显式 | — | lifecycle | experiment | [542fb0eadd](https://github.com/DaveGamble/cJSON/commit/542fb0eadd3db62630c1eb958e685f1d8e30694e) (2024-05-13) |
| V3-23 | V3-23_libyaml_840b65c406 | 阴 | 显式 | — | input_format | experiment | [840b65c406](https://github.com/yaml/libyaml/commit/840b65c40675e2d06bf40405ad3f12dec7f35923) (2024-05-20) |
| V3-24 | V3-24_libcbor_031dc9eb75 | 阴 | 显式 | — | input_format | experiment | [031dc9eb75](https://github.com/PJK/libcbor/commit/031dc9eb7583aaff47f2b0182ef0558c7f5c8870) (2026-09-17) |
| V3-25 | V3-25_cmark_d8de8c7686 | 阴 | 显式 | — | configuration | experiment | [d8de8c7686](https://github.com/commonmark/cmark/commit/d8de8c7686e439ea6ae0e659ef5a86a16d1262d0) (2024-04-02) |
| V3-26 | V3-26_lz4_950c1cecda | 阴 | 显式 | — | state | experiment | [950c1cecda](https://github.com/lz4/lz4/commit/950c1cecda204fdb9b93ec492a1cbe5fcb5d2a76) (2026-10-09) |
| V3-27 | V3-27_miniz_9eedb97176 | 阴 | 显式 | — | lifecycle | experiment | [9eedb97176](https://github.com/richgel999/miniz/commit/9eedb97176408008a2263cef9b4bac5c7f955d4f) (2022-02-27) |
| V3-28 | V3-28_zstd_ed6953772f | 阴 | 显式 | — | configuration | experiment | [ed6953772f](https://github.com/facebook/zstd/commit/ed6953772f41ff9308dd958a35e24ec613b83878) (2023-05-22) |
| V3-29 | V3-29_tinyxml2_26ab0bd591 | 阴 | 显式 | — | mix（lifecycle, state） | experiment | [26ab0bd591](https://github.com/leethomason/tinyxml2/commit/26ab0bd591bdfb7991cc76e3d1348ddf8aa33934) (2026-05-23) |
| V3-30 | V3-30_md4c_1e82998ea3 | 阴 | 隐式 | — | mix（configuration, input_format） | experiment | [1e82998ea3](https://github.com/mity/md4c/commit/1e82998ea3619d4239ca5d0468370bf754bb2740) (2026-05-01) |
| V3-31 | V3-31_libxml2_02cc5c3609 | 阴 | 隐式 | — | api | experiment | [02cc5c3609](https://github.com/GNOME/libxml2/commit/02cc5c3609532709a180287a8d901fe31c452520) (2024-01-05) |
| V3-32 | V3-32_fmt_56e63078ff | 阴 | 隐式 | — | configuration | experiment | [56e63078ff](https://github.com/fmtlib/fmt/commit/56e63078ffa3db89d2ae82b38686c9e8f34d51d2) (2020-07-03) |
| V3-33 | V3-33_zstd_26486db9ab | 阴 | 隐式 | — | configuration | experiment | [26486db9ab](https://github.com/facebook/zstd/commit/26486db9ab20fdd8b8c77cdbafd46a338a3e1199) (2021-10-08) |
| V3-34 | V3-34_tinyobjloader_7b3ba0be71 | 阴 | 隐式 | — | input_format | experiment | [7b3ba0be71](https://github.com/tinyobjloader/tinyobjloader/commit/7b3ba0be7146b0414463203c31bdf6a9376accb2) (2024-01-27) |
| V3-35 | V3-35_libspng_e68ba5df57 | 阴 | 隐式 | — | input_format | experiment | [e68ba5df57](https://github.com/randy408/libspng/commit/e68ba5df571726bf001d9ea150980463ea395a75) (2023-04-28) |
| V3-36 | V3-36_expat_ab16d92270 | 阴 | 隐式 | — | state | experiment | [ab16d92270](https://github.com/libexpat/libexpat/commit/ab16d922704877438cb4d019745997fbfa8f9997) (2026-11-13) |
| V3-37 | V3-37_jansson_c52e770a3f | 阴 | 隐式 | — | lifecycle | experiment | [c52e770a3f](https://github.com/akheron/jansson/commit/c52e770a3f153701b0b41f9d76bd478a771f23ac) (2026-06-13) |
| V3-38 | V3-38_pugixml_a3fad540a7 | 阴 | 隐式 | — | mix（configuration, lifecycle） | experiment | [a3fad540a7](https://github.com/zeux/pugixml/commit/a3fad540a70bbba9349e8361aff8bff4dfdf7e67) (2020-09-10) |
| V3-39 | V3-39_cjson_5cc0e39f42 | 阴 | 隐式 | — | lifecycle | experiment | [5cc0e39f42](https://github.com/DaveGamble/cJSON/commit/5cc0e39f42dfe28cb8541f95fa2c513f0d550210) (2026-02-25) |
| V3-40 | V3-40_cmark_2734f21486 | 阴 | 隐式 | — | api | experiment | [2734f21486](https://github.com/commonmark/cmark/commit/2734f2148612767d28c12c17abd2e95d55d3f396) (2024-08-18) |
| V3-41 | V3-41_libyaml_8362c8dd96 | 阴 | 隐式 | — | state | experiment | [8362c8dd96](https://github.com/yaml/libyaml/commit/8362c8dd96b644bda4e4d24cc405ef7f0e642d21) (2026-05-05) |
| V3-42 | V3-42_zlib_767c4c9478 | 阴 | 显式 | — | state | experiment | [767c4c9478](https://github.com/madler/zlib/commit/767c4c947852e143f582c85f14cf573411df1b35) (2026-09-20) |
| V3-43 | V3-43_expat_ed80eaea0c | 阳 | 隐式 | 本次 | api | maintainer_fix | [ed80eaea0c](https://github.com/libexpat/libexpat/commit/ed80eaea0ce7179b56713fb22fe933b993aee814) (2026-04-20) |
| V3-44 | V3-44_libspng_3a115ee4bf | 阳 | 隐式 | 非本次 | mix（configuration, input_format） | maintainer_fix | [3a115ee4bf](https://github.com/randy408/libspng/commit/3a115ee4bf1292030370fabf4cf15723f4b660ab) (2019-01-26) |
| V3-45 | V3-45_nghttp2_d1e07ab6b7 | 阳 | 隐式 | 本次 | mix（configuration, input_format） | counterfactual_fix | [d1e07ab6b7](https://github.com/nghttp2/nghttp2/commit/d1e07ab6b728e7cba16f37ff17b5b6eb68c91e9d) (2022-06-13) |
| V3-46 | V3-46_nlohmann-json_8feaf8dc94 | 阳 | 显式 | 本次 | input_format | maintainer_fix | [8feaf8dc94](https://github.com/nlohmann/json/commit/8feaf8dc94a88393510637af36a24163c95a1b45) (2017-03-12) |
| V3-47 | V3-47_postgresql_b406478b87 | 阳 | 显式 | 本次 | lifecycle | maintainer_fix | [b406478b87](https://github.com/postgres/postgres/commit/b406478b87e2234c0be4ca4105eee3bb466a646b) (2021-08-05) |
| V3-48 | V3-48_binutils-gas_af3d7ab74f | 阳 | 显式 | 本次 | state | maintainer_fix | [af3d7ab74f](https://sourceware.org/git/?p=binutils-gdb.git;a=commit;h=af3d7ab74f0aff2eb2af68d0d1df2e27e5757ecd) (2022-07-09) |
| V3-49 | V3-49_zstd_0c9d297531 | 阴 | 显式 | — | state | experiment | [0c9d297531](https://github.com/facebook/zstd/commit/0c9d297531a9f15a717ff24604afc0843b3b1427) (2026-11-23) |
| V3-50 | V3-50_md4c_be8a0fec7e | 阴 | 显式 | — | input_format | experiment | [be8a0fec7e](https://github.com/mity/md4c/commit/be8a0fec7ec0aacb1bfb365da2813e5b693d24f0) (2026-10-19) |
| V3-51 | V3-51_nghttp2_00fa1bf621 | 阴 | 显式 | — | api | experiment | [00fa1bf621](https://github.com/nghttp2/nghttp2/commit/00fa1bf6210be56606b287912b562284774f4e59) (2026-11-22) |
| V3-52 | V3-52_brotli_ff2b03fcdc | 阴 | 显式 | — | lifecycle | experiment | [ff2b03fcdc](https://github.com/google/brotli/commit/ff2b03fcdc183b3e2fdb4c633f4608d04913b26a) (2026-11-25) |
| V3-53 | V3-53_libxml2_2034036d2e | 阴 | 隐式 | — | input_format | experiment | [2034036d2e](https://github.com/GNOME/libxml2/commit/2034036d2e8d5f1eac8302aa477ff563aa4670c6) (2026-10-27) |
| V3-54 | V3-54_ntpsec_32a950f65 | 阳 | 显式 | 本次 | api | oss_fuzz_fix | [32a950f65a](https://github.com/ntpsec/ntpsec/commit/32a950f65ad6fe90d04e90c597416f0377d008e0) (2026-03-25) |
| V3-55 | V3-55_libcbor_dd5676a597 | 阳 | 隐式 | 本次 | state | counterfactual_fix | [dd5676a597](https://github.com/PJK/libcbor/commit/dd5676a5971eaff9d8cf1f737c9844db0a5a1e05) (2026-03-22) |
| V3-56 | V3-56_pcre2_05aafb2e30 | 阳 | 隐式 | 本次 | api | coupled_commit | [05aafb2e30](https://github.com/PCRE2Project/pcre2/commit/05aafb2e308e5529e3fd5fed45bae253eebed75b) (2024-04-24) |
| V3-57 | V3-57_cmark_5260bdd5d0 | 阴 | 显式 | — | lifecycle | experiment | [5260bdd5d0](https://github.com/commonmark/cmark/commit/5260bdd5d0a1654a4166678c76b8d1300d07108c) (2026-11-10) |
| V3-58 | V3-58_lz4_c842bb6873 | 阳 | 隐式 | 本次 | configuration | static_analysis | [c842bb6873](https://github.com/lz4/lz4/commit/c842bb68739803f3b1ad4a611aa8a54fbc8a2ec9) (2026-11-22) |
| V3-59 | V3-59_cmark_8c9c5e4ee1 | 阴 | 显式 | — | state | experiment | [8c9c5e4ee1](https://github.com/commonmark/cmark/commit/8c9c5e4ee1e065bbef9081ddb7c0f024e462c3f5) (2026-11-06) |
| V3-60 | V3-60_md4c_205b7f758a | 阴 | 显式 | — | state | experiment | [205b7f758a](https://github.com/mity/md4c/commit/205b7f758a096dd5492bb37a15af6d4229be626f) (2026-10-13) |
| V3-61 | V3-61_nghttp2_652e4c65d1 | 阳 | 隐式 | 本次 | configuration | static_analysis | [652e4c65d1](https://github.com/nghttp2/nghttp2/commit/652e4c65d11cd09a130ea1d9a02cf40909f33ae4) (2026-11-18) |
| V3-62 | V3-62_memcached_9723c0ea8e | 阳 | 显式 | 本次 | mix（api, configuration） | historical_fix | [9723c0ea8e](https://github.com/memcached/memcached/commit/9723c0ea8ec1237b8364410ba982af8ea020a2b6) (2023-10-09) |
| V3-63 | V3-63_libxml2_77e50422b7 | 阴 | 显式 | — | input_format | experiment | [77e50422b7](https://github.com/GNOME/libxml2/commit/77e50422b70a618dd884973f09516032cc5464b1) (2026-11-03) |
| V3-64 | V3-64_nghttp2_77218b3775 | 阴 | 显式 | — | state | experiment | [77218b3775](https://github.com/nghttp2/nghttp2/commit/77218b3775f79d4ed18033f962a142ecdf8677d8) (2026-11-07) |
| V3-65 | V3-65_haproxy_c6cfa7cb4a | 阳 | 显式 | 本次 | input_format | oss_fuzz_fix | [c6cfa7cb4a](https://github.com/HAProxy/haproxy/commit/c6cfa7cb4acc850b480d6e1fd6f3ec74cf690546) (2024-08-07) |
| V3-66 | V3-66_brotli_0ed4268a44 | 阴 | 显式 | — | api | experiment | [0ed4268a44](https://github.com/google/brotli/commit/0ed4268a4401abcb4472096340477cf4af7d1a2b) (2026-02-27) |
| V3-67 | V3-67_cmark_a2a5e6990d | 阴 | 隐式 | — | input_format | experiment | [a2a5e6990d](https://github.com/commonmark/cmark/commit/a2a5e6990d283c1ec227c6f5742c7845bb9512b5) (2026-10-28) |
| V3-68 | V3-68_lz4_4c29e7f4b3 | 阴 | 显式 | — | api | experiment | [4c29e7f4b3](https://github.com/lz4/lz4/commit/4c29e7f4b3b328c19b0a5387c03f9d48ed4082a9) (2026-11-22) |
| V3-69 | V3-69_libcbor_541926fc82 | 阴 | 显式 | — | mix（lifecycle, api） | experiment | [541926fc82](https://github.com/PJK/libcbor/commit/541926fc82a9a059526e79d24118d12f98618ddc) (2026-08-23) |
| V3-70 | V3-70_libcbor_d5222afb97 | 阳 | 隐式 | 本次 | lifecycle | counterfactual_fix | [d5222afb97](https://github.com/PJK/libcbor/commit/d5222afb97ef6fa3b71e25176b954f85736c4598) (2026-03-22) |
| V3-71 | V3-71_libxml2_c8eaf2236f | 阴 | 显式 | — | configuration | experiment | [c8eaf2236f](https://github.com/GNOME/libxml2/commit/c8eaf2236ff16667970f96f3f01e119c99d38ab2) (2026-07-02) |
| V3-72 | V3-72_utf8proc_701fbc4ed8 | 阴 | 显式 | — | api | experiment | [701fbc4ed8](https://github.com/JuliaStrings/utf8proc/commit/701fbc4ed8ac8b2a24634ef6587f9ff941b74831) (2024-12-31) |
| V3-73 | V3-73_libavif_be4cbb92c0 | 阳 | 显式 | 本次 | api | historical_fix | [be4cbb92c0](https://github.com/AOMediaCodec/libavif/commit/be4cbb92c087349bdd0df35bd202a711e29f988d) (2020-09-21) |
| V3-74 | V3-74_zstd_eb1c858841 | 阴 | 显式 | — | lifecycle | experiment | [eb1c858841](https://github.com/facebook/zstd/commit/eb1c858841e9e9846abee359e8130d46ed0243ab) (2026-11-11) |
| V3-75 | V3-75_xz_5d8a735db7 | 阴 | 显式 | — | lifecycle | experiment | [5d8a735db7](https://github.com/tukaani-project/xz/commit/5d8a735db7614599a7cd527af739c6e59370e3aa) (2026-11-22) |
| V3-76 | V3-76_inih_8e06f6b77b | 阴 | 显式 | — | input_format | experiment | [8e06f6b77b](https://github.com/benhoyt/inih/commit/8e06f6b77b5d4471bdc6d85ada81b67d37354a5c) (2025-10-25) |
| V3-77 | V3-77_libxml2_b06e036416 | 阴 | 显式 | — | configuration | experiment | [b06e036416](https://github.com/GNOME/libxml2/commit/b06e036416129bfafb8c288e8d9a9727e1ba50c2) (2026-05-04) |
| V3-78 | V3-78_cmark_33a3c4ddfa | 阴 | 隐式 | — | state | experiment | [33a3c4ddfa](https://github.com/commonmark/cmark/commit/33a3c4ddfa45701bbcb127f457e6cd989824903d) (2026-10-10) |
| V3-79 | V3-79_xz_9b4841c671 | 阴 | 显式 | — | state | experiment | [9b4841c671](https://github.com/tukaani-project/xz/commit/9b4841c671e63d49d210f9753cb118515a381f0a) (2026-11-04) |
| V3-80 | V3-80_libxml2_e41032ae9f | 阴 | 显式 | — | lifecycle | experiment | [e41032ae9f](https://github.com/GNOME/libxml2/commit/e41032ae9f94d0db2d1074eb68ac7d69bd9e0992) (2026-04-24) |
| V3-81 | V3-81_inih_2bbdec4a36 | 阴 | 隐式 | — | configuration | experiment | [2bbdec4a36](https://github.com/benhoyt/inih/commit/2bbdec4a366c8c39746ee0982e7ca0febbb044b6) (2026-09-27) |
| V3-82 | V3-82_pcre2_49d26bca00 | 阴 | 隐式 | — | configuration | experiment | [49d26bca00](https://github.com/PCRE2Project/pcre2/commit/49d26bca00694ae940adde6d8bd056d8bfc168fa) (2026-11-17) |
| V3-83 | V3-83_wasm3_625046b2ef | 阳 | 显式 | 本次 | lifecycle | oss_fuzz_fix | [625046b2ef](https://github.com/wasm3/wasm3/commit/625046b2ef1e6e2e06715315e0eb344dc6815051) (2026-09-25) |
| V3-84 | V3-84_md4c_c6942ef03e | 阳 | 显式 | 非本次 | api | maintainer_fix | [c6942ef03e](https://github.com/mity/md4c/commit/c6942ef03ed46a67bd9b3af8ce1eefd781622777) (2024-01-10) |
| V3-85 | V3-85_libplist_9fd3406bae | 阴 | 显式 | — | mix（api, lifecycle） | experiment | [9fd3406bae](https://github.com/libimobiledevice/libplist/commit/9fd3406baec5997d386cdb4c7492117604ba0a70) (2026-11-05) |
| V3-86 | V3-86_libplist_4dc93bc274 | 阴 | 显式 | — | mix（api, state） | experiment | [4dc93bc274](https://github.com/libimobiledevice/libplist/commit/4dc93bc274867b42aa82fc91ee4d5878d23a3f36) (2026-11-05) |
| V3-87 | V3-87_libucl_cfc7c634d9 | 阴 | 显式 | — | mix（input_format, state） | experiment | [cfc7c634d9](https://github.com/vstakhov/libucl/commit/cfc7c634d94808cb36bdfea85a4375c79aa9f24f) (2026-10-29) |
| V3-88 | V3-88_libcbor_2824966b40 | 阴 | 显式 | — | mix（api, state） | experiment | [2824966b40](https://github.com/PJK/libcbor/commit/2824966b409a065df6490966334a2c09beb1b104) (2026-09-16) |
| V3-89 | V3-89_miniz_e5700656b3 | 阳 | 显式 | 非本次 | configuration | oss_fuzz_fix | [e5700656b3](https://github.com/richgel999/miniz/commit/e5700656b34b732f8d4e5df87cb0de00a6c8f319) (2023-11-19) |
| V3-90 | V3-90_libcbor_7d0b10eb4c | 阴 | 隐式 | — | lifecycle | experiment | [7d0b10eb4c](https://github.com/PJK/libcbor/commit/7d0b10eb4c59c9b227f04899741de5db802e06a0) (2026-11-15) |
| V3-91 | V3-91_libcbor_77ab5a90aa | 阴 | 显式 | — | configuration | experiment | [77ab5a90aa](https://github.com/PJK/libcbor/commit/77ab5a90aa284bbd3f2b66918126edb89f92303c) (2026-11-15) |
| V3-92 | V3-92_libexif_cf37dc79 | 阳 | 隐式 | 非本次 | api | historical_fix | [cf37dc7934](https://github.com/libexif/libexif/commit/cf37dc7934bbb10dc5d0c17db260a25aa2831595) (2020-01-18) |
| V3-93 | V3-93_spdlog_147bf04d | 阳 | 隐式 | 本次 | api | counterfactual_fix | [147bf04d08](https://github.com/gabime/spdlog/commit/147bf04d08cd3348a0991eb1bb61a5488f860e01) (2019-08-28) |
| V3-94 | V3-94_zstd_24a1aff155 | 阴 | 隐式 | — | input_format | experiment | [24a1aff155](https://github.com/facebook/zstd/commit/24a1aff1553a3cc1a886c5210734c5d4a0fec839) (2026-11-17) |
| V3-95 | V3-95_zstd_06e948c689 | 阴 | 隐式 | — | lifecycle | experiment | [06e948c689](https://github.com/facebook/zstd/commit/06e948c6899877d299d4271fd79ec210cd60951d) (2026-11-15) |
| V3-96 | V3-96_libplist_8b48fa72d3 | 阴 | 显式 | — | mix（api, state） | experiment | [8b48fa72d3](https://github.com/libimobiledevice/libplist/commit/8b48fa72d359de89215f50cbf6ac8c77ae5de9b4) (2026-09-27) |
| V3-97 | V3-97_expat_b1d03960 | 阳 | 隐式 | 本次 | mix（api, state, configuration） | counterfactual_fix | b1d039607d (2021-04-19) |
| V3-98 | V3-98_pcre2_1e78b77382 | 阳 | 隐式 | 本次 | api | counterfactual_fix | [1e78b77382](https://github.com/PCRE2Project/pcre2/commit/1e78b77382564b4cc9991e486652d4b105d8ee35) (2023-08-06) |
| V3-99 | V3-99_libyaml_2ca0fab2b9 | 阴 | 隐式 | — | state | experiment | [2ca0fab2b9](https://github.com/yaml/libyaml/commit/2ca0fab2b9102fc90baeb244e011579b7d38b1b4) (2026-05-05) |
| V3-100 | V3-100_libyaml_51843fe482 | 阴 | 隐式 | — | state | experiment | [51843fe482](https://github.com/yaml/libyaml/commit/51843fe48257c6b7b6e70cdec1db634f64a40818) (2024-04-08) |
| V3-101 | V3-101_libyaml_f41d3600d6 | 阴 | 隐式 | — | input_format | experiment | [f41d3600d6](https://github.com/yaml/libyaml/commit/f41d3600d6497046b4532706b3729d049061d856) (2020-06-01) |
| V3-102 | V3-102_libplist_f252f243f9 | 阴 | 隐式 | — | state | experiment | [f252f243f9](https://github.com/libimobiledevice/libplist/commit/f252f243f9774b2b830172b49aa340d6994d8081) (2026-11-05) |
| V3-103 | V3-103_libplist_621886ffc0 | 阴 | 隐式 | — | state | experiment | [621886ffc0](https://github.com/libimobiledevice/libplist/commit/621886ffc072699a530530fe544f828b9b2a8ef8) (2026-11-05) |
| V3-104 | V3-104_libplist_3cfe224752 | 阴 | 隐式 | — | input_format | experiment | [3cfe224752](https://github.com/libimobiledevice/libplist/commit/3cfe22475244cc1e924b6fd189234c130d6c5914) (2026-11-07) |
| V3-105 | V3-105_jansson_e972497b96 | 阴 | 隐式 | — | input_format | experiment | [e972497b96](https://github.com/akheron/jansson/commit/e972497b965c165f0f4db29d6f2aab43fde43553) (2026-11-23) |
| V3-106 | V3-106_cmark_f4a3a00bc7 | 阴 | 隐式 | — | state | experiment | [f4a3a00bc7](https://github.com/commonmark/cmark/commit/f4a3a00bc7d28b9e45f13e0674e2fbd95161d9e1) (2026-05-27) |
| V3-107 | V3-107_pcre2_ffa64a462e | 阴 | 隐式 | — | configuration | experiment | [ffa64a462e](https://github.com/PCRE2Project/pcre2/commit/ffa64a462e1d31b2c8afd15634e1e4f7072e0a71) (2026-09-25) |
| V3-108 | V3-108_libplist_9ef0d05265 | 阴 | 隐式 | — | api | experiment | [9ef0d05265](https://github.com/libimobiledevice/libplist/commit/9ef0d05265198ede1fd14271ab3f4812d34ebe2e) (2026-02-08) |
| V3-109 | V3-109_zstd_cbbc114e5d | 阴 | 显式 | — | configuration | experiment | [cbbc114e5d](https://github.com/facebook/zstd/commit/cbbc114e5db96a14b2bdee19ce48b8e6f2aa18b1) (2026-09-14) |
| V3-110 | V3-110_libplist_d0e6ef114a | 阴 | 隐式 | — | api | experiment | [d0e6ef114a](https://github.com/libimobiledevice/libplist/commit/d0e6ef114aef98c410e59e30cc203489ddf3ba52) (2026-01-23) |
| V3-111 | V3-111_lz4_4f78fe8e10 | 阴 | 隐式 | — | mix（api, state） | experiment | [4f78fe8e10](https://github.com/lz4/lz4/commit/4f78fe8e100103214f2f1a8e51dd6e0ab648d5d5) (2026-11-21) |
| V3-112 | V3-112_jansson_1f875ce6df | 阴 | 隐式 | — | configuration | experiment | [1f875ce6df](https://github.com/akheron/jansson/commit/1f875ce6df1cd345519a5c62211d1820c9cd6578) (2025-07-14) |
| V3-113 | V3-113_cmark_327914af72 | 阴 | 隐式 | — | configuration | experiment | [327914af72](https://github.com/commonmark/cmark/commit/327914af72570b4861df7d9d75553e30ee1d39fb) (2026-10-10) |
| V3-114 | V3-114_cmark_93e4801bd3 | 阴 | 隐式 | — | api | experiment | [93e4801bd3](https://github.com/commonmark/cmark/commit/93e4801bd39ac6ce859a24fbbaef043c2cc8daab) (2026-06-10) |
| V3-115 | V3-115_cmark_2cea26678d | 阴 | 隐式 | — | lifecycle | experiment | [2cea26678d](https://github.com/commonmark/cmark/commit/2cea26678d490438b8b1d0f7fd85b72f926227b1) (2026-06-06) |
| V3-116 | V3-116_pcre2_d7bd2cf85c | 阴 | 显式 | — | configuration | experiment | [d7bd2cf85c](https://github.com/PCRE2Project/pcre2/commit/d7bd2cf85cc59e2f76f46958cc861be6c92da5f0) (2026-10-07) |
| V3-117 | V3-117_cmark_546b30e8ef | 阴 | 隐式 | — | configuration | experiment | [546b30e8ef](https://github.com/commonmark/cmark/commit/546b30e8efdc3958a6feb471095800eb14c9cc1e) (2026-11-06) |
| V3-118 | V3-118_cmark_798dce5dd6 | 阴 | 隐式 | — | api | experiment | [798dce5dd6](https://github.com/commonmark/cmark/commit/798dce5dd631da7947e4c49b3f6862a580b300e0) (2026-02-22) |
| V3-119 | V3-119_cmark_57926f0241 | 阴 | 隐式 | — | lifecycle | experiment | [57926f0241](https://github.com/commonmark/cmark/commit/57926f02417fcdd305111a79b85af217a69b4a7e) (2025-09-03) |
| V3-120 | V3-120_libmicrohttpd2_81e09d29ed | 阳 | 显式 | 本次 | lifecycle | oss_fuzz_fix | [81e09d29ed](https://git.gnunet.org/libmicrohttpd2.git/commit/81e09d29ede48bc9443bd8e86c9d090ec74991e0) (2026-07-14) |
| V3-121 | V3-121_md4c_89a9bf422f | 阴 | 隐式 | — | api | experiment | [89a9bf422f](https://github.com/mity/md4c/commit/89a9bf422f9fe1bd45aaa0af6e14b2be60d57ac1) (2026-10-13) |
| V3-122 | V3-122_md4c_11e0b309e9 | 阴 | 隐式 | — | lifecycle | experiment | [11e0b309e9](https://github.com/mity/md4c/commit/11e0b309e9b349ebb705a47f08e2f82fcf2634a4) (2026-09-28) |
| V3-123 | V3-123_lz4_0b0e3330bc | 阳 | 显式 | 非本次 | lifecycle | oss_fuzz_fix | [0b0e3330bc](https://github.com/lz4/lz4/commit/0b0e3330bcc62b8582ce6fee3a7465391f7b56c7) (2022-07-10) |
| V3-124 | V3-124_libevent_0797e20783 | 阳 | 显式 | 非本次 | lifecycle | oss_fuzz_fix | [0797e20783](https://github.com/libevent/libevent/commit/0797e207839f7cfe1333474dac1745a0973b7a2f) (2023-09-02) |
| V3-125 | V3-125_unbound_bc703c9129 | 阳 | 显式 | 本次 | state | oss_fuzz_fix | [bc703c9129](https://github.com/NLnetLabs/unbound/commit/bc703c91293fa33b23a79e8499c2ef7b9933680d) (2026-05-20) |
| V3-126 | V3-126_libcbor_4232592f40 | 阴 | 隐式 | — | api | experiment | [4232592f40](https://github.com/PJK/libcbor/commit/4232592f4033220e779354288fc6ac5f188aab46) (2026-10-29) |
| V3-127 | V3-127_libxml2_944cc23c84 | 阳 | 显式 | 本次 | state | historical_fix | [944cc23c84](https://github.com/GNOME/libxml2/commit/944cc23c84b979353b2d2c6e9921299ffd8f9b70) (2024-07-03) |
| V3-128 | V3-128_nghttp2_7262774042 | 阴 | 显式 | — | lifecycle | experiment | [7262774042](https://github.com/nghttp2/nghttp2/commit/7262774042b8f2cebfa2c80784e87f9d2d66e02a) (2026-11-20) |
| V3-129 | V3-129_wabt_2304811313 | 阳 | 显式 | 本次 | lifecycle | counterfactual_fix | [2304811313](https://github.com/WebAssembly/wabt/commit/2304811313bc496fe49054181693c518dbfef4d6) (2026-06-22) |
| V3-130 | V3-130_pcre2_53897aac03 | 阴 | 隐式 | — | lifecycle | experiment | [53897aac03](https://github.com/PCRE2Project/pcre2/commit/53897aac0361175613d88897a952e22aafe72814) (2026-11-14) |
| V3-131 | V3-131_cmark_d56b4bdced | 阴 | 隐式 | — | mix（a, p, i,  , (, s, t, r, b, u, f,  , l, e, n, g, t, h,  , i, n, t, -, >, p, t, r, d, i, f, f, _, t, ),  , +,  , s, t, a, t, e, /, b, u, f, f, e, r,  , (, b, u, f, f, e, r,  , g, r, o, w, t, h, ,,  , U, T, F, -, 8, )） | experiment | [d56b4bdced](https://github.com/commonmark/cmark/commit/d56b4bdced7563c7bd596f8f80dd0521eb8ca34a) (2026-11-10) |
| V3-132 | V3-132_md4c_6240bca7f2 | 阴 | 隐式 | — | mix（api, input_format） | experiment | [6240bca7f2](https://github.com/mity/md4c/commit/6240bca7f2c39b9981086c021030295b6013c53b) (2026-10-19) |
| V3-133 | V3-133_md4c_f895c2bbdf | 阴 | 隐式 | — | mix（input_format, state） | experiment | [f895c2bbdf](https://github.com/mity/md4c/commit/f895c2bbdf8fe6fdcd5f5b5cc9edd2e29e6342b1) (2026-10-13) |
| V3-134 | V3-134_cmark_b6232e95c0 | 阴 | 隐式 | — | mix（api, state） | experiment | [b6232e95c0](https://github.com/commonmark/cmark/commit/b6232e95c028eee78cdbc84a608815d6a945909c) (2026-05-29) |
| V3-135 | V3-135_zlib_5c47755331 | 阳 | 显式 | 非本次 | state | oss_fuzz_fix | [5c47755331](https://github.com/madler/zlib/commit/5c47755331cb7354133b82f357ed767578c95649) (2026-02-11) |
| V3-136 | V3-136_cmark_76cbc2d916 | 阳 | 显式 | 非本次 | configuration | oss_fuzz_fix | [76cbc2d916](https://github.com/commonmark/cmark/commit/76cbc2d9162c1154327a746b8ad0d3f1a72b1b30) (2024-01-15) |
| V3-137 | V3-137_njs_ef08c95850 | 阳 | 显式 | 本次 | mix（api, configuration） | historical_fix | [ef08c95850](https://github.com/nginx/njs/commit/ef08c9585090b1c41df45a9101a1ba850b6e55ef) (2019-07-30) |
| V3-138 | V3-138_expat_03cff0d6cd | 阴 | 显式 | — | input_format | experiment | [03cff0d6cd](https://github.com/libexpat/libexpat/commit/03cff0d6cd682f49da36919158e7811f85963858) (2026-05-22) |
| V3-139 | V3-139_openh264_3164a792a8 | 阳 | 显式 | 本次 | configuration | historical_fix | [3164a792a8](https://github.com/cisco/openh264/commit/3164a792a8a22f9d7456c7e2db9280ce5cc7e31b) (2022-05-27) |
| V3-140 | V3-140_expat_dc156ea168 | 阴 | 显式 | — | api | experiment | [dc156ea168](https://github.com/libexpat/libexpat/commit/dc156ea1685f8c162f9798c5d8c1e32d23d2ab2f) (2022-04-20) |
| V3-141 | V3-141_yara_1b2989eee3e8 | 阳 | 显式 | 本次 | configuration | historical_fix | [1b2989eee3](https://github.com/VirusTotal/yara/commit/1b2989eee3e8c3ecb223640b7694a722bc5808ef) (2022-12-19) |
| V3-142 | V3-142_libcbor_87eb753be4 | 阴 | 隐式 | — | mix（api, input_format） | experiment | [87eb753be4](https://github.com/PJK/libcbor/commit/87eb753be456ec72fa6f54c9f26b81db1ade8a1e) (2026-09-16) |
| V3-143 | V3-143_expat_d97a123d0b | 阴 | 显式 | — | state | experiment | [d97a123d0b](https://github.com/libexpat/libexpat/commit/d97a123d0b48f6a36f3bcc1984b4c287243718fc) (2022-01-29) |
| V3-144 | V3-144_ntpsec_ecc1b5ef974 | 阳 | 显式 | 本次 | mix（api, configuration） | oss_fuzz_fix | [ecc1b5ef97](https://github.com/ntpsec/ntpsec/commit/ecc1b5ef974d617166c58aa2f308136c39666d77) (2026-04-22) |
| V3-145 | V3-145_cmark_1252411448 | 阴 | 显式 | — | input_format | experiment | [1252411448](https://github.com/commonmark/cmark/commit/12524114480b87a1ea16be8e84df5b9945297d02) (2026-10-10) |
| V3-146 | V3-146_zlib_63a623cb69 | 阳 | 显式 | 非本次 | api | oss_fuzz_fix | [63a623cb69](https://github.com/madler/zlib/commit/63a623cb69cca9c562cce651c578ad4160c2cf00) (2026-03-09) |
| V3-147 | V3-147_glslang_589431af5c | 阳 | 显式 | 本次 | configuration | historical_fix | [589431af5c](https://github.com/KhronosGroup/glslang/commit/589431af5c86b0be3cc23175258451be1f5d25b3) (2023-08-09) |
| V3-148 | V3-148_jbig2dec_27817ffbb6 | 阳 | 显式 | 本次 | input_format | historical_fix | [27817ffbb6](https://github.com/ArtifexSoftware/jbig2dec/commit/27817ffbb6aa4ba9d3ef4601538c1f83a74de5b9) (2026-10-13) |
| V3-149 | V3-149_quickjs_3b45d155c7 | 阳 | 隐式 | 非本次 | input_format | historical_fix | [3b45d155c7](https://github.com/bellard/quickjs/commit/3b45d155c77bbdfe9177b1e03db830d2aff0b2a8) (2024-03-23) |
| V3-150 | V3-150_giflib_ee776f920f | 阳 | 隐式 | 非本次 | state | historical_fix | [ee776f920f](https://sourceforge.net/p/giflib/code/ci/ee776f920f144262f938738619a69e7d0af8e1ca/) (2019-02-11) |
| V3-151 | V3-151_openexr_0963ff1c4f | 阳 | 隐式 | 非本次 | state | historical_fix | [0963ff1c4f](https://github.com/AcademySoftwareFoundation/openexr/commit/0963ff1c4fcb3e748a9386685622747bfef00eb1) (2020-08-28) |
| V3-152 | V3-152_kimageformats_c97ee00f5e | 阳 | 隐式 | 本次 | input_format | historical_fix | [c97ee00f5e](https://github.com/KDE/kimageformats/commit/c97ee00f5e8c0c1caf836fa68416157b1a153e3a) (2025-01-05) |
| V3-153 | V3-153_kimageformats_4f2f2425d3 | 阳 | 隐式 | 本次 | mix（configuration, input_format） | historical_fix | [4f2f2425d3](https://github.com/KDE/kimageformats/commit/4f2f2425d3a93182bab80bc9e41d6429ea531c21) (2025-07-01) |
| V3-154 | V3-154_libplist_60d291941f | 阳 | 隐式 | 本次 | input_format | historical_fix | [60d291941f](https://github.com/libimobiledevice/libplist/commit/60d291941fadb72b66d11502710add5899e21a2d) (2023-01-08) |
| V3-155 | V3-155_libjpeg-turbo_7fec5074f9 | 阳 | 隐式 | 本次 | configuration | oss_fuzz_fix | [7fec5074f9](https://github.com/libjpeg-turbo/libjpeg-turbo/commit/7fec5074f962b20ed00b4f5da4533e1e8d4ed8ac) (2022-03-08) |
| V3-156 | V3-156_opus_5809b1a9a2 | 阳 | 隐式 | 本次 | input_format | historical_fix | [5809b1a9a2](https://github.com/xiph/opus/commit/5809b1a9a2522f813cc67aa56617617f27c3a583) (2024-06-28) |
| V3-157 | V3-157_haproxy_daf378d2b4 | 阳 | 显式 | 非本次 | api | oss_fuzz_fix | [daf378d2b4](https://github.com/HAProxy/haproxy/commit/daf378d2b4bd11fa1bd3714b44d372eb0f3a755e) (2026-03-31) |
| V3-158 | V3-158_libevent_532abdbe62 | 阳 | 隐式 | 非本次 | state | oss_fuzz_fix | [n/a — 无库侧引](n/a（introduced_by_this_change=false，无库侧引入 commit）) (n/a) |
| V3-159 | V3-159_libraw_fde7ad289c | 阳 | 隐式 | 非本次 | configuration | historical_fix | [fde7ad289c](https://github.com/LibRaw/LibRaw/commit/fde7ad289c3ec218bdfa064b28fe301428b38a01) (2022-03-03) |
| V3-160 | V3-160_cairo_4c1987b0f0 | 阳 | 隐式 | 本次 | lifecycle | counterfactual_fix | [4c1987b0f0](https://gitlab.freedesktop.org/cairo/cairo/-/commit/4c1987b0f090586f8c7fa5b4ceaf4f9b0bf66999) (2023-09-17) |
| V3-161 | V3-161_libarchive_d5b74d5ccc | 阳 | 隐式 | 非本次 | lifecycle | oss_fuzz_fix | [n/a — 无单一引](https://github.com/libarchive/libarchive/commit/6c222e59f461 (passphrase API 起源，非退化引入点)) (n/a) |
| V3-162 | V3-162_libpng_838b2e89ad | 阳 | 显式 | 非本次 | mix（lifecycle, api） | oss_fuzz_fix | [838b2e89ad](https://github.com/pnggroup/libpng/commit/838b2e89ad5882597d24ce3c47c8d7461492cc97) (2026-03-06) |
| V3-163 | V3-163_libyaml_d94076d68f | 阳 | 隐式 | 非本次 | api | oss_fuzz_fix | [n/a — 无单一引](n/a（非本次引入）) (n/a) |
| V3-164 | V3-164_cairo_1adaf1e7c5 | 阳 | 隐式 | 非本次 | lifecycle | historical_fix | [1adaf1e7c5](https://gitlab.freedesktop.org/cairo/cairo/-/commit/1adaf1e7c58f062481e635feba0cb1308f9c6a01) (2026-03-02) |
| V3-165 | V3-165_speex_3675fa9bf6 | 阳 | 隐式 | 非本次 | configuration | oss_fuzz_fix | [n/a — 无库侧引](n/a（introduced_by_this_change=false，无库侧引入 commit）) (n/a) |
| V3-166 | V3-166_gdk-pixbuf_e244e64313 | 阳 | 隐式 | 非本次 | mix（api, lifecycle） | oss_fuzz_fix | [n/a — 无单一引](n/a（introduced_by_this_change=false，无单一引入 commit）) (n/a) |
| V3-167 | V3-167_lcms_d5394562c8 | 阳 | 隐式 | 非本次 | mix（api, lifecycle） | oss_fuzz_fix | [n/a — 无库侧引](n/a（introduced_by_this_change=false，无库侧引入 commit）) (n/a) |
| V3-168 | V3-168_brotli_c48ebca4a8 | 阳 | 显式 | 非本次 | configuration | oss_fuzz_fix | [c48ebca4a8](https://github.com/google/brotli/commit/c48ebca4a8d852eae4a6f1c7609878a784649f41) (2022-12-20) |
| V3-169 | V3-169_tidy-html5_d08ddc2860 | 阳 | 显式 | 非本次 | lifecycle | historical_fix | [d08ddc2860](https://github.com/htacg/tidy-html5/commit/d08ddc2860aa95ba8e301343a30837f157977cba) (2022-01-25) |
| V3-170 | V3-170_bzip2_66c46b8c94 | 阳 | 显式 | 非本次 | mix（api, lifecycle） | historical_fix | [66c46b8c94](https://gitlab.com/bzip2/bzip2/-/commit/66c46b8c9436613fd81bc5d03f63a61933a4dcc3) (2023-05-31) |
| V3-171 | V3-171_libxml2_8af55c8d20 | 阳 | 显式 | 本次 | input_format | oss_fuzz_fix | [8af55c8d20](https://github.com/GNOME/libxml2/commit/8af55c8d207134689b9f99ece45a8cdd525f7c4f) (2024-07-10) |
| V3-172 | V3-172_lz4_192161e97e | 阳 | 显式 | 非本次 | input_format | oss_fuzz_fix | [n/a — 无单一引](n/a（introduced_by_this_change=false，无单一引入 commit）) (n/a) |
| V3-173 | V3-173_lz4_73ee988e95 | 阳 | 显式 | 非本次 | state | oss_fuzz_fix | [n/a — 无单一引](n/a（introduced_by_this_change=false，无单一引入 commit）) (n/a) |
| V3-174 | V3-174_lzo_0083878c23 | 阳 | 显式 | 非本次 | input_format | historical_fix | [0083878c23](https://github.com/nemequ/lzo/commit/0083878c235a89ef96a009d1ff0b500f3a364e4b) (2017-03-01) |
| V3-175 | V3-175_jbig2dec_7e45faa81d | 阳 | 显式 | 非本次 | state | historical_fix | [7e45faa81d](https://github.com/ArtifexSoftware/jbig2dec/commit/7e45faa81deadc4a3b4419a9e76a17782e8034f4) (2020-02-12) |
| V3-176 | V3-176_haproxy_5b52df4c4d | 阳 | 显式 | 本次 | api | oss_fuzz_fix | [5b52df4c4d](https://github.com/haproxy/haproxy/commit/5b52df4c4d05ddcbcfdec9792520d2495614547c) (2024-08-07) |
| V3-177 | V3-177_nginx_b6b2a45fb6 | 阳 | 显式 | 本次 | state | historical_fix | [b6b2a45fb6](https://github.com/nginx/nginx/commit/b6b2a45fb6824185889373cc0af070c4a90c1b4a) (2021-09-30) |
| V3-178 | V3-178_zlib_51b2667cb4 | 阳 | 显式 | 非本次 | mix（lifecycle, input_format） | oss_fuzz_fix | [51b2667cb4](https://github.com/madler/zlib/commit/51b2667cb4e02a583a8be55abd995421dccbfec0) (2026-03-27) |
| V3-179 | V3-179_wasm3_ea6ad90913 | 阴 | 显式 | — | input_format | experiment | [ea6ad90913](https://github.com/wasm3/wasm3/commit/ea6ad909139a22d224c5d77796421d6ffa91b05f) (2026-09-25) |
| V3-180 | V3-180_wasm3_4d860236c6 | 阴 | 显式 | — | configuration | experiment | [4d860236c6](https://github.com/wasm3/wasm3/commit/4d860236c6a59db33d9a00c2c092e5e90fc58402) (2026-09-23) |
| V3-181 | V3-181_wasm3_0228c02233 | 阴 | 显式 | — | api | experiment | [0228c02233](https://github.com/wasm3/wasm3/commit/0228c02233f6f4f5d3a85ab0b14244a2ebadc1ba) (2026-09-28) |
| V3-182 | V3-182_zlib_3aa4dea668 | 阳 | 显式 | 非本次 | input_format | oss_fuzz_fix | [n/a — 无单一引](n/a（introduced_by_this_change=false，无库侧引入 commit）) (n/a) |
| V3-183 | V3-183_libspng_72cc7f18 | 阳 | 隐式 | 本次 | mix（configuration, input_format） | counterfactual_fix | [72cc7f1888](https://github.com/randy408/libspng/commit/72cc7f18880773b7eb48f2654e1fbaec35aa5cad) (2021-07-08) |
| V3-184 | V3-184_binutils_45a7f5a29d | 阳 | 隐式 | 本次 | state | historical_fix | [45a7f5a29d](https://sourceware.org/git/?p=binutils-gdb.git;a=commit;h=45a7f5a29de78755dd0d5e8f7beaf2bd07736d20) (2024-10-02) |
| V3-185 | V3-185_pcre2_daa1429acc | 阳 | 隐式 | 非本次 | configuration | counterfactual_fix | [daa1429acc](https://github.com/PCRE2Project/pcre2/commit/daa1429acc5aa6ecd0815b8c9198944d363d001f) (2026-11-16) |
| V3-186 | V3-186_pcre2_0705b4a358 | 阳 | 隐式 | 非本次 | api | counterfactual_fix | [0705b4a358](https://github.com/PCRE2Project/pcre2/commit/0705b4a358eca084a1e6159efa29cbf6d3aea095) (2026-11-17) |
| V3-187 | V3-187_cjson_6d9f2443ab | 阳 | 隐式 | 非本次 | lifecycle | counterfactual_fix | [6d9f2443ab](https://github.com/DaveGamble/cJSON/commit/6d9f2443ab071f86e5d9b43025a40929ec41c46c) (2026-09-16) |
| V3-188 | V3-188_pcre2_45e52d60a5 | 阳 | 隐式 | 非本次 | input_format | counterfactual_fix | [45e52d60a5](https://github.com/PCRE2Project/pcre2/commit/45e52d60a5f81950904e91b698aad826d9e84587) (2026-11-16) |
| V3-189 | V3-189_pcre2_d569612994 | 阳 | 隐式 | 非本次 | mix（i, n, p, u, t, _, f, o, r, m, a, t,  , (, s, e, r, i, a, l, i, z, e, d,  , b, i, n, a, r, y,  , w, i, r, e,  , f, o, r, m, a, t,  , v, i, a,  , p, c, r, e, 2, _, s, e, r, i, a, l, i, z, e, _, e, n, c, o, d, e, /, d, e, c, o, d, e, ),  , +,  , l, i, f, e, c, y, c, l, e,  , (, o, w, n, e, r, s, h, i, p,  , r, e, l, e, a, s, e,  , o, f,  , t, h, e,  , s, e, r, i, a, l, i, z, e, d,  , b, u, f, f, e, r,  , v, i, a,  , p, c, r, e, 2, _, s, e, r, i, a, l, i, z, e, _, f, r, e, e, )） | counterfactual_fix | [d569612994](https://github.com/PCRE2Project/pcre2/commit/d569612994d8e44eddef1d88a4640355e2f68c30) (2026-11-16) |
| V3-190 | V3-190_xz_52b65f1316 | 阳 | 隐式 | 本次 | lifecycle | counterfactual_fix | [52b65f1316](https://github.com/tukaani-project/xz/commit/52b65f131648806254a3566a1dda23df61237c7e) (2026-11-22) |
| V3-191 | V3-191_pcre2_b868b411e2 | 阳 | 隐式 | 本次 | state | counterfactual_fix | [b868b411e2](https://github.com/PCRE2Project/pcre2/commit/b868b411e2180e39f1c66828db3c5fb13a654bbe) (2024-09-21) |
| V3-192 | V3-192_pcre2_e855f38a58 | 阳 | 隐式 | 非本次 | input_format | counterfactual_fix | [e855f38a58](https://github.com/PCRE2Project/pcre2/commit/e855f38a5870b7d74c24172abfc421b0c471f04a) (2026-11-13) |

## 扩展样本

`extension/` 有 7 个目录，均不计入主集。

| 编号 | 目录 | 标签 | 可见性 | 引入 | 类型 | ground truth | M | 说明 |
|---|---|---|---|---|---|---|---|---|
| V3-12 | V3-12_inih_498f34b786-CompileError | 阳 | 隐式 | 非本次 | configuration | counterfactual_fix | [498f34b786](https://github.com/benhoyt/inih/commit/498f34b78610cf9e42197d22730c91f942431ea4) (2025-07-10) | extension |
| V3-13 | V3-13_fmt_5420bcce2d | 阳 | 隐式 | 本次 | configuration | counterfactual_fix | [5420bcce2d](https://github.com/fmtlib/fmt/commit/5420bcce2d29f10129ea75bc863cf52ddd03ac29) (2019-11-18) | extension |
| V3-18 | V3-18_libxml2_2829a21a95 | 阳 | 隐式 / 显式 | 本次 | ['lifecycle', 'api'] | counterfactual_fix | [2829a21a95](https://github.com/GNOME/libxml2/commit/2829a21a956d2d11bb533aaa4a7298918580569d) (2023-12-21) | extension |
| V3-19 | V3-19_utf8proc_3522df61f0 | 阳 | 隐式 | 本次 | configuration | experiment | [3522df61f0](https://github.com/JuliaStrings/utf8proc/commit/3522df61f03ecb1e5787696c901b8bce23705855) (2026-10-12) | extension |
| V3-33 | V3-33_zlib_fd366384cf-HarnessBroken | 阴 | 隐式 | — | configuration | experiment | [fd366384cf](https://github.com/madler/zlib/commit/fd366384cf324d750596feb03be44ddf4d1e6acd) (2026-01-05) | extension |
| V3-36 | V3-36_expat_34b598c5f5 | 阳 | 隐式 | 本次 | state | experiment | [34b598c5f5](https://github.com/libexpat/libexpat/commit/34b598c5f594b015c513c73f06e7ced3323edbf1) (2024-01-30) | extension |
| V3-49 | V3-49_zstd_9c3265a53f | 阳 | 显式 | 本次 | mix（api, state） | coupled_commit | [9c3265a53f](https://github.com/facebook/zstd/commit/9c3265a53f0431d388b00d420d7ee7418207e174) (2018-12-10) | extension |

## 更多信息

- 单条样本的证据、理由和验证结果：对应目录中的 `label.json`、`meta.json`、`NOTES.md` 和 `verification/`
- 判定标准、采集偏差、工具链：`dataset.json` 的相关字段
- 复验：`collection_tools/tools/verify_v6.py <dataset 根目录>`，需要上游仓库的本地克隆
