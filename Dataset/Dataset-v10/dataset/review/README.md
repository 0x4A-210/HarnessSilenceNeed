# Dataset-v10 标签审核 V3-49–V3-96

主集 V3-49 至 V3-96 共 48 条。42 条保留原标注且未发现需修订之处。6 条已修订 label.json 的理由、证据或缺口行号（49、53、79、83、90、93），V3-79 经双版本游标对照发现原阴性的反证；正式数据集尚未迁移分类。第 49、53、79 条已独立运行并记录逐行覆盖，证据只支持部分路径。第 90 条的固定语料可到达被改动的构建逻辑，其他分支覆盖见实验明细。

表中“标注修订”指本地数据集的修改，“harness 修复”指样本程序或实验补丁的状态。编译复测后，34 条旧入口通过语法检查，3 条出现预期的编译诊断，11 条未取得独立编译结论。对 3 条出现预期诊断的样本，另用临时候选修复完成了链接和单输入运行。覆盖数据区分本次运行与样本原有实验。

| 样本 | 当前标签 | 判断 | 审核依据或错误原因 | 是否修复及修复内容 | 标注修订 |
| --- | --- | --- | --- | --- | --- |
| [V3-49_zstd_0c9d297531](../cases/negative/explicit/state/V3-49_zstd_0c9d297531) | negative / explicit / state | 部分确认 | 第 308 行清零辅助函数调用命中 1 次，第 136 行实际清零语句命中 0 次。调用可达，实际清零未验证。 | 未见 harness 修复，是否需要修改待确认。 | 已修订 |
| [V3-50_md4c_be8a0fec7e](../cases/negative/explicit/input_format/V3-50_md4c_be8a0fec7e) | negative / explicit / input_format | 正确（现有证据） | 库侧变化：本次提交改写 md_analyze_line() 里判定一行所属『隐式父容器』（列表嵌套层级）的快捷逻辑：原来只在『与上一行 beg 完全相同』时整段套用缓存区间 [last_n_implicit_parents_beg, last_n_implicit_parents_end]，现在改为在逐个推进 n_parents 跳过非引用容器的循环内，只要当前 n_parents 落在缓存区间内就直接跳到区间末尾。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 3/3。 项目 diff 涉及 `src/md4c.c`。旧 harness 源文件包括 `fuzz-mdhtml.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-51_nghttp2_00fa1bf621](../cases/negative/explicit/api/V3-51_nghttp2_00fa1bf621) | negative / explicit / api | 正确（现有证据） | 库侧变化：本次提交重写 nghttp2 内部缓冲 nghttp2_buf 的初始化与扩容：nghttp2_buf_init() 不再把结构清零，而是让 begin/end/pos/last/mark 全部指向一个静态哨兵字节 inibuf（空缓冲的新表示），nghttp2_buf_free() 与 nghttp2_buf_reserve() 据此判断『尚未真正分配』并改用基于偏移的 realloc，以避免对空指针做指针算术。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 1/1。 项目 diff 涉及 `lib/nghttp2_buf.c, lib/nghttp2_session.c`。旧 harness 源文件包括 `fuzz_target.cc`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-52_brotli_ff2b03fcdc](../cases/negative/explicit/lifecycle/V3-52_brotli_ff2b03fcdc) | negative / explicit / lifecycle | 正确（现有证据） | 第 35 行调用惰性初始化并判断结果，固定回放命中 59 次。第 36 行是初始化失败时返回，0 次与正常解码一致。 | 未见 harness 修复，是否需要修改待确认。 | 无 |
| [V3-53_libxml2_2034036d2e](../cases/negative/silent/input_format/V3-53_libxml2_2034036d2e) | negative / silent / input_format | 阴性标注证据不足，待复裁 | 366 份固定输入无新增崩溃，第 860、861 行均未命中；三个 fuzz 种子对第 860 行分别命中 4716、19958、22629 次，第 861 行均为 0。固定回放未达到阴性覆盖要求。 | 未见 harness 修复，是否需要修改待确认。 | 已修订 |
| [V3-54_ntpsec_32a950f65](../cases/positive/explicit/introduced/api/V3-54_ntpsec_32a950f65) | positive / explicit / api / 本次 | 正确（现有证据） | 旧 setup.c 缺少库变更新引用的 DNS 函数桩，记录显示链接失败。 项目 diff 涉及 `include/ntp_dns.h, ntpd/ntp_proto.c, ntpd/nts_client.c`。旧 harness 源文件包括 `FuzzClient.c, FuzzExtens.c, FuzzServer.c, setup.c`。 | 已有 H，补上 dns_take_pool 函数桩，修复后构建成功。 | 无 |
| [V3-55_libcbor_dd5676a597](../cases/positive/silent/introduced/state/V3-55_libcbor_dd5676a597) | positive / silent / state / 本次 | 正确（现有证据） | 旧 CBOR harness 未调用新增的结构相等比较，记录显示数组和映射比较缺乏覆盖。 项目 diff 涉及 `src/cbor/common.c, src/cbor/common.h, test/structurally_equal_test.c`。旧 harness 源文件包括 `cbor_load_fuzzer.cc`。 | 有实验补丁，添加结构相等比较调用。上游合并未证实。 | 无 |
| [V3-56_pcre2_05aafb2e30](../cases/positive/silent/introduced/api/V3-56_pcre2_05aafb2e30) | positive / silent / api / 本次 | 正确（现有证据） | 库新增编译后模式长度上限，旧 harness 未设置该限制。 项目 diff 涉及 `src/pcre2_compile.c, src/pcre2_context.c, src/pcre2_error.c`。旧 harness 源文件包括 `pcre2_fuzzsupport.c`。 | 同一提交更新 harness，设置编译后模式长度限制。 | 无 |
| [V3-57_cmark_5260bdd5d0](../cases/negative/explicit/lifecycle/V3-57_cmark_5260bdd5d0) | negative / explicit / lifecycle | 正确（现有证据） | 库侧变化：本次提交修复 cmark 内部字符串缓冲增长时的整数溢出：S_strbuf_grow_by() 原先直接用 buf->size + add 作为目标容量，当二者之和回绕为负时会跳过增长；现在改为当 add 超过 INT32_MAX - buf->size 时取 INT32_MAX（随后由 cmark_strbuf_grow 触及上限报错），否则照常。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 1/1。 项目 diff 涉及 `src/blocks.c, src/buffer.c`。旧 harness 源文件包括 `cmark-fuzz.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-58_lz4_c842bb6873](../cases/positive/silent/introduced/configuration/V3-58_lz4_c842bb6873) | positive / silent / configuration / 本次 | 正确（静态证据） | 已读 fuzz_data_producer.c，生成器限制块大小枚举范围，并把低于下限的值改为默认值。源码支持标注的配置缺口。 | 未见修复记录。 | 无 |
| [V3-59_cmark_8c9c5e4ee1](../cases/negative/explicit/state/V3-59_cmark_8c9c5e4ee1) | negative / explicit / state | 正确（现有证据） | 库侧变化：本次提交修正列表项『是否曾有内容』的跨行状态跟踪：当一个充当引用定义的空节点在 finalize 时被移除，若其父节点是列表项，则给父节点打上 CMARK_NODE__ITEM_HAD_CONTENT 标志；随后 parse_node_item_prefix 在遇到空行续行时，除看 first_child 外也看该标志，以正确判断列表项是否该结束。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 2/2。 项目 diff 涉及 `src/blocks.c, src/node.h`。旧 harness 源文件包括 `cmark-fuzz.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-60_md4c_205b7f758a](../cases/negative/explicit/state/V3-60_md4c_205b7f758a) | negative / explicit / state | 正确（现有证据） | 库侧变化：本次提交修正『两个空行后列表项是否应闭合』的判定：给 MD_CONTAINER 新增 li_block_byte_end 与 li_has_content 两个跨行维护的状态字段，在 md_enter_child_containers 里记录列表项 opener 之后的字节位置，并在 md_analyze_line 里据这两个状态（而非旧的按 block 字节大小启发式）判断是否弹出列表项。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 2/2。 项目 diff 涉及 `src/md4c.c`。旧 harness 源文件包括 `fuzz-mdhtml.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-61_nghttp2_652e4c65d1](../cases/positive/silent/introduced/configuration/V3-61_nghttp2_652e4c65d1) | positive / silent / configuration / 本次 | 正确（静态证据） | 已读旧 fuzz_target.cc，唯一提交的本地 setting 为 MAX_CONCURRENT_STREAMS，后续输入进入接收接口。源码支持本地上限配置缺口。 | 未见修复记录。 | 无 |
| [V3-62_memcached_9723c0ea8e](../cases/positive/explicit/introduced/mix/V3-62_memcached_9723c0ea8e) | positive / explicit / mix / 本次 | 正确（现有证据） | proxy_init 参数变化和新增构建对象分别影响编译和链接，支持混合标签。 项目 diff 涉及 `items.c, items.h, logger.c`。旧 harness 源文件包括 `fuzzer_proxy.c`。 | 已有 H，更新 proxy_init 调用并把限流实现加入构建。 | 无 |
| [V3-63_libxml2_77e50422b7](../cases/negative/explicit/input_format/V3-63_libxml2_77e50422b7) | negative / explicit / input_format | 正确（现有证据） | 库侧变化：本次提交修正 xmlNormalizePath() 里对绝对路径 dot-segment（./ 与 ../）移除的判断：原先在决定是否保留前导分隔符时看的是已写出的 out[0]，现在改看输入 path[0]，使绝对路径的规范化更正确。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 0/1。 项目 diff 涉及 `uri.c`。旧 harness 源文件包括 `fuzz.c, xml.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-64_nghttp2_77218b3775](../cases/negative/explicit/state/V3-64_nghttp2_77218b3775) | negative / explicit / state | 正确（现有证据） | 库侧变化：本次提交（Merge pull request #2976 from nghttp2/fix-field-name-check）修改了 lib/nghttp2_helper.c, tests/nghttp2_http_test.c。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 3/3。 项目 diff 涉及 `lib/nghttp2_helper.c, tests/nghttp2_http_test.c`。旧 harness 源文件包括 `fuzz_target.cc`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-65_haproxy_c6cfa7cb4a](../cases/positive/explicit/introduced/input_format/V3-65_haproxy_c6cfa7cb4a) | positive / explicit / input_format / 本次 | 正确（现有证据） | 配置解析从文件路径参数切换到内存结构体，旧入口无法链接。 项目 diff 涉及 `addons/ot/src/parser.c, include/haproxy/cfgparse.h, src/cfgparse.c`。旧 harness 源文件包括 `fuzz_cfg_parser.c, fuzz_hpack_decode.c`。 | 已有 H，harness 从输入构建 cfgfile 并调用 parse_cfg。 | 无 |
| [V3-66_brotli_0ed4268a44](../cases/negative/explicit/api/V3-66_brotli_0ed4268a44) | negative / explicit / api | 正确（现有证据） | 库侧变化：本次提交把 brotli 解码内部的块切换辅助函数 DecodeBlockTypeAndLength / DecodeLiteralBlockSwitchInternal 的返回类型从 BROTLI_BOOL 改为 BrotliDecoderErrorCode，使它们在缺输入时返回 NEEDS_MORE_INPUT、格式错误时返回具体错误码（而非笼统的 FALSE），从而更早、更精确地报告非法流；调用方在同一提交内同步适配。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 2/2。 项目 diff 涉及 `c/dec/decode.c, c/include/brotli/decode.h`。旧 harness 源文件包括 `decode_fuzzer.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-67_cmark_a2a5e6990d](../cases/negative/silent/input_format/V3-67_cmark_a2a5e6990d) | negative / silent / input_format | 正确（现有证据） | 库侧变化：本次提交把实体引用与反斜杠转义的解码合并为单遍函数 cmark_unescape_string（src/inlines.c）：在一次遍历里扫描普通字符段并整体拷贝，遇到反斜杠按标点转义处理，遇到 & 调用 houdini_unescape_ent 解码实体，从而保证被转义的 & 不会再启动实体、已解码的实体也不会再被当作反斜杠转义。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 5/5。 项目 diff 涉及 `src/blocks.c, src/inlines.c, src/inlines.h`。旧 harness 源文件包括 `cmark-fuzz.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-68_lz4_4c29e7f4b3](../cases/negative/explicit/api/V3-68_lz4_4c29e7f4b3) | negative / explicit / api | 正确（现有证据） | 库侧变化：本次提交在 LZ4 核心压缩函数 LZ4_compress_generic_validated() 里把局部变量 current 重命名为 curIndex（并同步更新 assert、LZ4_putIndexOnHash 调用与 DEBUGLOG 文本），是一次纯命名/可读性整理，压缩行为与字节输出完全不变。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 2/2。 项目 diff 涉及 `lib/lz4.c`。旧 harness 源文件包括 `compress_frame_fuzzer.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-69_libcbor_541926fc82](../cases/negative/explicit/mix/V3-69_libcbor_541926fc82) | negative / explicit / mix | 正确（现有证据） | 库侧变化：本次提交（Inline cbor_incref and cbor_decref fast paths，PR #434）同时触及两个维度：一是对象引用计数的**生命周期**处理——cbor_incref/cbor_decref 从统一的 _cbor_refcount 加锁路径改为在计数未共享时内联自增/自减，只有共享计数才回落到加锁路径；二是**对外头文件 api**——common.h 里把引用计数结构拆成嵌套结构并调整声明。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 23/23。 项目 diff 涉及 `src/cbor/common.c, src/cbor/common.h`。旧 harness 源文件包括 `cbor_load_fuzzer.cc`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-70_libcbor_d5222afb97](../cases/positive/silent/introduced/lifecycle/V3-70_libcbor_d5222afb97) | positive / silent / lifecycle / 本次 | 正确（现有证据） | 旧 CBOR harness 未调用新增映射查找，记录支持查找与引用计数路径缺口。 项目 diff 涉及 `src/cbor/common.h, src/cbor/maps.c, src/cbor/maps.h`。旧 harness 源文件包括 `cbor_load_fuzzer.cc`。 | 有实验补丁，增加映射查找并释放返回的引用。上游合并未证实。 | 无 |
| [V3-71_libxml2_c8eaf2236f](../cases/negative/explicit/configuration/V3-71_libxml2_c8eaf2236f) | negative / explicit / configuration | 正确（现有证据） | 库侧变化：本次提交修复当放大上限 maxAmpl 被设为 0 时的除零/逻辑问题：xmlParserEntityCheck() 现在先判 ctxt->maxAmpl > 0 再比较展开大小，xmlCtxtSetMaxAmplification() 在 maxAmpl==0 时直接返回（0 表示用默认、不启用自定义上限）。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 1/1。 项目 diff 涉及 `parser.c`。旧 harness 源文件包括 `fuzz.c, xml.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-72_utf8proc_701fbc4ed8](../cases/negative/explicit/api/V3-72_utf8proc_701fbc4ed8) | negative / explicit / api | 正确（现有证据） | 库侧变化：本次提交在 utf8proc_normalize_utf32() 的组合（composition）循环里把 current_char / current_property 的声明从函数作用域下移到循环体内，并统一使用 int32_t，属于作用域收紧与类型一致性的内部整理，规范化算法与输出完全不变。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 2/2。 项目 diff 涉及 `utf8proc.c, utf8proc_data.c`。旧 harness 源文件包括 `fuzzer.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-73_libavif_be4cbb92c0](../cases/positive/explicit/introduced/api/V3-73_libavif_be4cbb92c0) | positive / explicit / api / 本次 | 正确（现有证据） | 旧 harness 继续给 avifDecoderParse 传第二个参数，构建记录显示参数数量不符。 项目 diff 涉及 `apps/avifdec.c, examples/avif_example1.c, include/avif/avif.h`。旧 harness 源文件包括 `avif_decode_fuzzer.cc`。 | 已有 H，先绑定内存输入，再按新签名解析。 本地候选修复已链接并单输入运行，退出码 0。 | 无 |
| [V3-74_zstd_eb1c858841](../cases/negative/explicit/lifecycle/V3-74_zstd_eb1c858841) | negative / explicit / lifecycle | 正确（现有证据） | 库侧变化：本次提交调整解码上下文初始化的内存管理：ZSTD_initDCtx_internal() 新增 ZSTD_customMem 参数，在初始化时直接把 customMem 写入 dctx（而非由各调用方在调用后另行赋值），ZSTD_initStaticDCtx / ZSTD_createDCtx_internal 相应改为传入 customMem。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 1/1。 项目 diff 涉及 `lib/decompress/zstd_decompress.c, lib/zstd.h, tests/fuzzer.c`。旧 harness 源文件包括 `stream_decompress.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-75_xz_5d8a735db7](../cases/negative/explicit/lifecycle/V3-75_xz_5d8a735db7) | negative / explicit / lifecycle | 正确（现有证据） | 库侧变化：本次提交把 lzma_strm_init() 里 strm->total_in / total_out 的清零提前到函数开头（在分配内部结构之前），使得即便初始化中途出错，API 文档承诺的『这两个计数会被初始化』也成立（旧版仅在成功末尾清零）。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 2/2。 项目 diff 涉及 `src/liblzma/common/common.c`。旧 harness 源文件包括 `fuzz_decode_alone.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-76_inih_8e06f6b77b](../cases/negative/explicit/input_format/V3-76_inih_8e06f6b77b) | negative / explicit / input_format | 正确（现有证据） | 库侧变化：本次提交修复 ini_parse_stream() 读取一行时的越界读：原先直接用 abyss[strlen(abyss)-1] 判断行尾换行，当 abyss 为空串时 strlen-1 会回绕造成 OOB；现在先取 abyss_len=strlen(abyss) 再判 abyss_len>0。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 0/2。 项目 diff 涉及 `ini.c`。旧 harness 源文件包括 `inihfuzz.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-77_libxml2_b06e036416](../cases/negative/explicit/configuration/V3-77_libxml2_b06e036416) | negative / explicit / configuration | 正确（现有证据） | 库侧变化：本次提交（xmlIO: Check for int overflow before calling writecallback）修改了 xmlIO.c。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 5/5。 项目 diff 涉及 `xmlIO.c`。旧 harness 源文件包括 `xml.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-78_cmark_33a3c4ddfa](../cases/negative/silent/state/V3-78_cmark_33a3c4ddfa) | negative / silent / state | 正确（现有证据） | 库侧变化：本次提交（Blocks: 处理 cmark_parser_feed 中的零长度块）修改 cmark 的 src/blocks.c。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 1/1。 项目 diff 涉及 `api_test/main.c, src/blocks.c`。旧 harness 源文件包括 `cmark-fuzz.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-79_xz_9b4841c671](../cases/negative/explicit/state/V3-79_xz_9b4841c671) | negative / explicit / state | 原阴性有受控回放反证；建议隐式阳性、非本次引入，待多种子验收 | 旧入口首次给出半段数据，后续补给从原起点重新开始。仅修正输入游标后，两份带结束标记的项目正常样本均命中第 859 行。 | 实验修复已运行；未查证上游修复。 | 已修订 |
| [V3-80_libxml2_e41032ae9f](../cases/negative/explicit/lifecycle/V3-80_libxml2_e41032ae9f) | negative / explicit / lifecycle | 正确（现有证据） | 库侧变化：本次提交给 xmlDictAddQString()（把『前缀:本地名』这类限定名存入字符串字典池）的字符串池按指数增长时加上溢出检查：增长 size *= 4 之前先判 size < (SIZE_MAX - sizeof(xmlDictStrings)) / 4，避免乘法回绕，必要时回退到刚好够用的大小。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 0/2。 项目 diff 涉及 `dict.c`。旧 harness 源文件包括 `fuzz.c, xml.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-81_inih_2bbdec4a36](../cases/negative/silent/configuration/V3-81_inih_2bbdec4a36) | negative / silent / configuration | 正确（现有证据） | 库侧变化：本次提交把 ini.c 里写死的 MAX_SECTION/MAX_NAME（各 50）上移为 ini.h 中可被构建期覆盖的公开宏 INI_MAX_SECTION/INI_MAX_NAME（默认值不变），并在 meson_options.txt 里新增对应开关；ini_parse_stream 的栈缓冲区改为使用这两个宏作为大小。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 2/2。 项目 diff 涉及 `ini.c, ini.h`。旧 harness 源文件包括 `inihfuzz.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-82_pcre2_49d26bca00](../cases/negative/silent/configuration/V3-82_pcre2_49d26bca00) | negative / silent / configuration | 正确（现有证据） | 库侧变化：本次提交修正 pcre2_dfa_match 中 PCRE2_DFA_RESTART 的合理性检查(数量计算有误),并在 wscount 超 INT_MAX 时钳制为 INT_MAX(workspace 用 int 索引)。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 1/1。 项目 diff 涉及 `src/pcre2_dfa_match.c`。旧 harness 源文件包括 `pcre2_fuzzsupport.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-83_wasm3_625046b2ef](../cases/positive/explicit/introduced/lifecycle/V3-83_wasm3_625046b2ef) | positive / explicit / lifecycle / 本次 | 错误（说明字段） | 显式阳性和本次引入有构建记录支持。原 label.json 写成 m3_SetResourceLimits，diff 声明的是单数 m3_SetResourceLimit。已更正说明。 项目 diff 涉及 `platforms/app/main.c, source/m3_config.h, source/m3_env.c`。旧 harness 源文件包括 `fuzzer.c`。 | 库侧调用已迁移到单数 API。现有构建矩阵只有旧 harness 的前后两组，OSS-Fuzz harness 修复需确认。 本地候选修复已链接并单输入运行，退出码 0。 | 已修订 |
| [V3-84_md4c_c6942ef03e](../cases/positive/explicit/preexisting/api/V3-84_md4c_c6942ef03e) | positive / explicit / api / 非本次 | 正确（现有证据） | 旧 harness 的 ize 拼写错误在变更前已存在，两侧均有构建失败记录。 项目 diff 涉及 `src/md4c.c`。旧 harness 源文件包括 `fuzz-mdhtml.c`。 | 已有 H，将 ize 改为 size，修复后构建成功。 本地候选修复已链接并单输入运行，退出码 0。 | 无 |
| [V3-85_libplist_9fd3406bae](../cases/negative/explicit/mix/V3-85_libplist_9fd3406bae) | negative / explicit / mix | 正确（现有证据） | 库侧变化：本次提交（Fix leaks and crashes on allocation failure）系统性地加固分配失败路径：在 bplist.c 引入 bplist_node_new() 包装（node_create 失败时记录并释放 data，再把 NULL 返回给调用方，避免继续用空节点）；在 plist.c 重写整棵树的释放逻辑为无需额外内存的迭代式深度优先遍历（先用 node_first_child 一路走到最深子节点，再 node_detach 逐级回收，因此释放过程本身不会因 OOM 失败而泄漏整棵树）；jplist.c/xplist.c 补相应检查。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 7/7。 项目 diff 涉及 `src/bplist.c, src/jplist.c, src/plist.c`。旧 harness 源文件包括 `xplist_fuzzer.cc`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-86_libplist_4dc93bc274](../cases/negative/explicit/mix/V3-86_libplist_4dc93bc274) | negative / explicit / mix | 正确（现有证据） | 库侧变化：本次提交（Harden allocation failure handling and size arithmetic）在 12 个文件里系统性加固两类问题：一是尺寸/容量运算的整数溢出防护（bytearray/ptrarray/hashtable 里在扩容前检查 initial > SIZE_MAX-(PAGE_SIZE-1) 等；xplist.c 的 text_parts_get_content 在累加各段长度前检查 tp->length > SIZE_MAX-1-total_length），二是对外错误传播（给 text_parts_get_content 增加 err/requires_free 出参，各 out-*.c、plist.c 在分配失败时返回明确错误码）。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 3/3。 项目 diff 涉及 `src/bplist.c, src/bytearray.c, src/hashtable.c`。旧 harness 源文件包括 `xplist_fuzzer.cc`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-87_libucl_cfc7c634d9](../cases/negative/explicit/mix/V3-87_libucl_cfc7c634d9) | negative / explicit / mix | 正确（现有证据） | 库侧变化：本次提交（Fail or clamp numbers that do not fit their integer type）在 5 个文件里加固数字处理：新增 ucl_lex_num_mul()（给数字乘以 k/m/g 等倍率后缀前，先检查 *lv > INT64_MAX/mult \|\| *lv < INT64_MIN/mult，溢出则返回 false）与 ucl_lex_double_to_int()（把解析出的 double 转成 int64 前，校验其在 [-2^63, 2^63) 范围内，NaN/越界返回 false）；ucl_parser.c 的数字解析据此改写，ucl_emitter_utils.c/ucl_util.c/ucl.h/lua 同步调整。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 3/3。 项目 diff 涉及 `include/ucl.h, lua/lua_ucl.c, src/ucl_emitter_utils.c`。旧 harness 源文件包括 `ucl_add_string_fuzzer.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-88_libcbor_2824966b40](../cases/negative/explicit/mix/V3-88_libcbor_2824966b40) | negative / explicit / mix | 正确（现有证据） | 库侧变化：本次提交（Don't fail on malloc(0) returning NULL when building zero-size definite maps/arrays，PR #437）修正一个可移植性缺陷：C 标准允许 malloc(0) 返回 NULL，旧代码把它当作分配失败，导致零长度 definite 数组/映射构建失败。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 5/5。 项目 diff 涉及 `src/cbor.c, src/cbor/arrays.c, src/cbor/arrays.h`。旧 harness 源文件包括 `cbor_load_fuzzer.cc`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-89_miniz_e5700656b3](../cases/positive/explicit/preexisting/configuration/V3-89_miniz_e5700656b3) | positive / explicit / configuration / 非本次 | 正确（现有证据） | OSS-Fuzz 构建在变更前就受默认测试目标和缺失生成头文件影响。 项目 diff 涉及 `miniz_zip.c`。旧 harness 源文件包括 `见构建脚本`。 | 已有 H，生成 miniz_export.h 并关闭 BUILD_TESTS。 | 无 |
| [V3-90_libcbor_7d0b10eb4c](../cases/negative/silent/lifecycle/V3-90_libcbor_7d0b10eb4c) | negative / silent / lifecycle | 原证据描述错误，已修订 | 固定回放在第 36、39、44、45 行各命中 10800 次，支持旧入口到达改动逻辑。原说明误称全段覆盖为零。 | 未见 harness 修复，是否需要修改待确认。 | 已修订 |
| [V3-91_libcbor_77ab5a90aa](../cases/negative/explicit/configuration/V3-91_libcbor_77ab5a90aa) | negative / explicit / configuration | 正确（现有证据） | 库侧变化：本次提交（Preallocate definite arrays and maps only as far as the input can hold，PR #469）引入一个编译期配置上限 CBOR_MAX_UNCHECKED_DECLARED_SIZE（默认 16，经 CMake 选项可调）：对于声明元素数超过该上限的 definite 数组/映射，解码器不再按声明尺寸盲目预分配，而是由新增的 _cbor_builder_preallocation() 计算“输入剩余字节能容纳多少项”，只预分配这部分，并在后续元素到来时逐步扩容；声明尺寸与实际输入不符时会在本该失败的位置失败，同时避免超大的声明尺寸导致内存耗尽。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 5/5。 项目 diff 涉及 `examples/capped_alloc.c, src/cbor.c, src/cbor.h`。旧 harness 源文件包括 `cbor_load_fuzzer.cc`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-92_libexif_cf37dc79](../cases/positive/silent/preexisting/api/V3-92_libexif_cf37dc79) | positive / silent / api / 非本次 | 正确（现有证据） | 旧 harness 只遍历普通 EXIF 条目，已有记录支持 MakerNote 访问缺口与本次变更无关。 项目 diff 涉及 `libexif/exif-utils.c`。旧 harness 源文件包括 `exif_loader_fuzzer.cc`。 | 记录有 H，增加 test_exif_data 遍历 MakerNote。实验也记录补充覆盖。 | 无 |
| [V3-93_spdlog_147bf04d](../cases/positive/silent/introduced/api/V3-93_spdlog_147bf04d) | positive / silent / api / 本次 | 正确（修复来源已核对） | 已找到 input/delta_h/V3-93_spdlog.diff，补丁在旧入口依次启用 backtrace、记录 debug 并转储。另用样本头文件独立编译并运行同一调用序列，输出包含写入的 debug 标记。counterfactual_fix 有对应本地补丁。 | 已有实验修复，补充 backtrace 调用。历史 H 的合并情况未独立核验。 | 已修订 gap.lines |
| [V3-94_zstd_24a1aff155](../cases/negative/silent/input_format/V3-94_zstd_24a1aff155) | negative / silent / input_format | 正确（现有证据） | 库侧变化：本次提交（decompress: complete empty-block validation and tracing）补全对空块的处理与追踪：在流式解码的空块快捷路径上，若块类型不是 bt_raw 则用 RETURN_ERROR_IF 报 corruption_detected（只有 raw 块允许空 payload）；对不带校验和的空末块补上缺失的 ZSTD_DCtx_trace_end 事件；并让 frame header 在 bufferless/buffered 流式追踪里只计数一次（streaming 路径记 zds->processedCSize = zds->lhSize）。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 1/3。 项目 diff 涉及 `lib/decompress/zstd_decompress.c, tests/zstreamtest.c`。旧 harness 源文件包括 `stream_decompress.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-95_zstd_06e948c689](../cases/negative/silent/lifecycle/V3-95_zstd_06e948c689) | negative / silent / lifecycle | 正确（现有证据） | 库侧变化：本次提交（decompress: preserve history after zero-byte output）修正解压历史端点 previousDstEnd 的维护时机：此前零容量解码虽跳过连续性更新，却仍改动 previousDstEnd，导致后续 match 引用到并不存在的历史；改动后只有在真正产出（或插入）了字节时，才把 previousDstEnd 推进到 dst+rSize（代码为 `if (rSize != 0) dctx->previousDstEnd = (char*)dst + rSize;`），零字节输出时保持历史端点不变、dst 可为 NULL。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 2/2。 项目 diff 涉及 `lib/decompress/zstd_decompress.c, lib/decompress/zstd_decompress_block.c, lib/decompress/zstd_decompress_internal.h`。旧 harness 源文件包括 `stream_decompress.c`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |
| [V3-96_libplist_8b48fa72d3](../cases/negative/explicit/mix/V3-96_libplist_8b48fa72d3) | negative / explicit / mix | 正确（现有证据） | 库侧变化：本次提交（ptrarray: Handle realloc() failure in ptr_array_insert()）为指针数组插入路径补上失败处理：ptr_array_insert() 在入口检查 pa/pa->pdata 是否为空（空则返回 -1），在 realloc 扩容失败时返回 -1（不再把 NULL 当作新数组），成功插入后返回 0；同时 bplist.c、plist.c、以及 hashtable 的调用点都改为检查 ptr_array_add() 的返回值，失败时置 PLIST_ERR_NO_MEM 并向上传播。 已有记录显示两侧构建成功、无新增崩溃，记录所选目标行覆盖 3/3。 项目 diff 涉及 `src/bplist.c, src/plist.c, src/ptrarray.c`。旧 harness 源文件包括 `xplist_fuzzer.cc`。 | 未见 harness 修复，现有证据支持无需修改。 | 无 |


## 本地 GCC 验证

| 样本 | 原 harness 对变更后头文件 | 候选修复对同一头文件 | 实际修改 |
| --- | --- | --- | --- |
| V3-73 | 退出码 1，avifDecoderParse 参数过多 | 退出码 0，先调用 avifDecoderSetIOMemory，成功后用单参数 avifDecoderParse | G++ 通过标准输入验证修正版，保留原 harness 样本 |
| V3-83 | 退出码 1，旧 m3_SetGasLimit 无声明 | 退出码 0，通过单数 m3_SetResourceLimit 分别设置内存字节和 gas 单位限制 | 更正 label.json 的 API 拼写，保留原 harness 样本 |
| V3-84 | 退出码 1，ize 未声明 | 退出码 0，将该处改成 size | GCC 通过标准输入验证修正版，保留原 harness 样本 |

上述验证均使用 GCC 或 G++ 的 -fsyntax-only。候选修复只用于语法编译，覆盖率和运行时行为仍须依据独立实验判断。

## 主集 48 条本地编译检查

对本地旧 harness 的 C/C++ fuzz 入口使用 GCC/G++ -fsyntax-only，头文件取自样本的变更后工作树。未用项目原有构建脚本生成头文件，也未执行最终链接。依赖缺失、构建宏缺失和 Windows 平台差异不计为标签错误。

| 编号 | 入口及结果 |
| --- | --- |
| V3-49 | stream_decompress.c：通过（补齐仓库内头文件搜索路径复测） |
| V3-50 | fuzz-mdhtml.c：通过 |
| V3-51 | fuzz_target.cc：通过 |
| V3-52 | decode_fuzzer.c：通过 |
| V3-53 | xml.c：libxml/xmlversion.h: No such file or directory |
| V3-54 | FuzzClient.c：arpa/inet.h: No such file or directory；FuzzExtens.c：arpa/inet.h: No such file or directory；FuzzServer.c：arpa/inet.h: No such file or directory |
| V3-55 | cbor_load_fuzzer.cc：cbor/cbor_export.h: No such file or directory |
| V3-56 | pcre2_fuzzsupport.c：sys/resource.h: No such file or directory |
| V3-57 | cmark-fuzz.c：cmark_export.h: No such file or directory |
| V3-58 | compress_frame_fuzzer.c：通过（补齐仓库内头文件搜索路径复测） |
| V3-59 | cmark-fuzz.c：cmark_export.h: No such file or directory |
| V3-60 | fuzz-mdhtml.c：通过 |
| V3-61 | fuzz_target.cc：通过 |
| V3-62 | fuzzer_proxy.c：sys/socket.h: No such file or directory |
| V3-63 | xml.c：libxml/xmlversion.h: No such file or directory |
| V3-64 | fuzz_target.cc：通过 |
| V3-65 | fuzz_cfg_parser.c：sys/socket.h: No such file or directory；fuzz_hpack_decode.c：sys/socket.h: No such file or directory |
| V3-66 | decode_fuzzer.c：通过 |
| V3-67 | cmark-fuzz.c：cmark_export.h: No such file or directory |
| V3-68 | compress_frame_fuzzer.c：通过（补齐仓库内头文件搜索路径复测） |
| V3-69 | cbor_load_fuzzer.cc：cbor/cbor_export.h: No such file or directory |
| V3-70 | cbor_load_fuzzer.cc：cbor/cbor_export.h: No such file or directory |
| V3-71 | xml.c：libxml/xmlversion.h: No such file or directory |
| V3-72 | fuzzer.c：通过 |
| V3-73 | avif_decode_fuzzer.cc：too many arguments to function 'avifResult avifDecoderParse(avifDecoder*)' |
| V3-74 | stream_decompress.c：通过（补齐仓库内头文件搜索路径复测） |
| V3-75 | fuzz_decode_alone.c：通过（补齐仓库内头文件搜索路径复测） |
| V3-76 | inihfuzz.c：通过 |
| V3-77 | xml.c：libxml/xmlversion.h: No such file or directory |
| V3-78 | cmark-fuzz.c：cmark_export.h: No such file or directory |
| V3-79 | fuzz_decode_alone.c：通过（补齐仓库内头文件搜索路径复测） |
| V3-80 | xml.c：libxml/xmlversion.h: No such file or directory |
| V3-81 | inihfuzz.c：通过 |
| V3-82 | pcre2_fuzzsupport.c：sys/resource.h: No such file or directory |
| V3-83 | fuzzer.c：implicit declaration of function 'm3_SetGasLimit'; did you mean 'd_m3FuzzGasLimit'? [-Wimplicit-function-declaration] |
| V3-84 | fuzz-mdhtml.c：'ize' undeclared (first use in this function); did you mean 'size'? |
| V3-85 | xplist_fuzzer.cc：通过 |
| V3-86 | xplist_fuzzer.cc：通过 |
| V3-87 | ucl_add_string_fuzzer.c：通过 |
| V3-88 | cbor_load_fuzzer.cc：cbor/cbor_export.h: No such file or directory |
| V3-89 | 未找到独立 C/C++ fuzz 入口 |
| V3-90 | cbor_load_fuzzer.cc：cbor/cbor_export.h: No such file or directory |
| V3-91 | cbor_load_fuzzer.cc：cbor/cbor_export.h: No such file or directory |
| V3-92 | exif_loader_fuzzer.cc：通过 |
| V3-93 | log_fuzzer.cc：fuzzer/FuzzedDataProvider.h: No such file or directory |
| V3-94 | stream_decompress.c：通过（补齐仓库内头文件搜索路径复测） |
| V3-95 | stream_decompress.c：通过（补齐仓库内头文件搜索路径复测） |
| V3-96 | xplist_fuzzer.cc：通过 |

首次检查（后续结果见 CMake 复测）：23 条旧入口语法检查通过，3 条复现样本所述的构建诊断，22 条受平台、依赖、构建配置或入口限制。编译通过无法证明隐式覆盖结论。

## 源码交叉核验

逐条按 diff 的新侧行号对照本地项目快照。分母为快照中存在的文本文件里可比的非空新增行，分子为内容逐字相符的行。该检查核验材料版本，不衡量运行覆盖。

| 样本 | 相符行 / 可比行 | 定位示例 |
| --- | --- | --- |
| V3-49 | 34/34 | lib/decompress/zstd_decompress_block.c:126 |
| V3-50 | 14/14 | src/md4c.c:6725 |
| V3-51 | 41/41 | lib/nghttp2_buf.c:32 |
| V3-52 | 37/37 | c/common/static_init.h:17 |
| V3-53 | 57/57 | testchar.c:984 |
| V3-54 | 29/29 | include/ntp_dns.h:9 |
| V3-55 | 652/652 | src/cbor/common.c:169 |
| V3-56 | 894/894 | src/pcre2_compile.c:811 |
| V3-57 | 11/11 | src/blocks.c:621 |
| V3-58 | 13/13 | lib/lz4frame.c:600 |
| V3-59 | 10/20 | src/blocks.c:292 |
| V3-60 | 47/47 | src/md4c.c:5356 |
| V3-61 | 170/170 | lib/nghttp2_session.c:394 |
| V3-62 | 1488/1488 | items.c:164 |
| V3-63 | 9/9 | uri.c:1510 |
| V3-64 | 25/25 | lib/nghttp2_helper.c:386 |
| V3-65 | 5/5 | addons/ot/src/parser.c:1105 |
| V3-66 | 58/58 | c/dec/decode.c:1179 |
| V3-67 | 36/61 | src/blocks.c:317 |
| V3-68 | 17/17 | lib/lz4.c:1138 |
| V3-69 | 86/86 | src/cbor/common.c:84 |
| V3-70 | 282/282 | src/cbor/common.h:409 |
| V3-71 | 4/4 | parser.c:468 |
| V3-72 | 10/10 | utf8proc.c:649 |
| V3-73 | 728/728 | apps/avifdec.c:44 |
| V3-74 | 85/85 | lib/decompress/zstd_decompress.c:251 |
| V3-75 | 5/5 | src/liblzma/common/common.c:182 |
| V3-76 | 3/3 | ini.c:124 |
| V3-77 | 16/16 | xmlIO.c:2466 |
| V3-78 | 20/20 | api_test/main.c:957 |
| V3-79 | 11/11 | src/liblzma/lzma/lzma_decoder.c:182 |
| V3-80 | 15/15 | dict.c:221 |
| V3-81 | 33/33 | ini.c:109 |
| V3-82 | 7/7 | src/pcre2_dfa_match.c:3888 |
| V3-83 | 1596/1596 | platforms/app/main.c:13 |
| V3-84 | 20/20 | src/md4c.c:195 |
| V3-85 | 84/84 | src/bplist.c:280 |
| V3-86 | 290/290 | src/bplist.c:400 |
| V3-87 | 217/217 | include/ucl.h:640 |
| V3-88 | 294/294 | src/cbor.c:324 |
| V3-89 | 3/3 | miniz_zip.c:44 |
| V3-90 | 624/624 | src/cbor/common.c:82 |
| V3-91 | 568/568 | examples/capped_alloc.c:14 |
| V3-92 | 2/2 | libexif/exif-utils.c:135 |
| V3-93 | 418/418 | bench/async_bench.cpp:51 |
| V3-94 | 178/178 | lib/decompress/zstd_decompress.c:1349 |
| V3-95 | 169/169 | lib/decompress/zstd_decompress.c:890 |
| V3-96 | 32/32 | src/bplist.c:879 |

### 覆盖证据勘误

- V3-53 的固定语料记录中，目标行 860、861 都是 0 次。单看固定语料不能判断该检查不可达，三个 fuzz 种子均实际命中判断行。patch_cov 汇总为 0.5，与这组固定回放的 0/2 必须分开解释。阴性主标签仍待确认。
- V3-90 的 evidence 声称第 33–45 行固定语料覆盖为零，但明细显示第 36、39、44、45 行各命中 10800 次。该证据描述错误，不能据此判定整条阴性标签错误。

## 标注修订记录

- V3-83：已修正 label.json 中的 API 名、阻塞原因和双语说明，删除缺少构建矩阵支持的“修复版已构建成功”结论。旧 harness 的阳性判断保留。gt_source 的上游归属仍缺独立凭据。
- V3-90：已将 label.json 的 evidence 和双语说明改为固定语料的实际命中数据，删除与阴性标签矛盾的退化描述。没有修改原始实验数据。

## CMake 生成头文件后复测

每条使用对应项目快照，在临时目录执行 CMake 配置，再用生成头文件编译原 harness。下表更新先前的缺头文件结果。

| 编号 | 本地复测 |
| --- | --- |
| V3-53 | 入口语法编译通过；CMake 配置成功 |
| V3-55 | 入口语法编译通过；CMake 配置成功 |
| V3-57 | 入口编译中断：implicit declaration of function 'fmemopen'; did you mean 'freopen'? [-Wimplicit-function-declaration]；CMake 配置成功 |
| V3-59 | 入口编译中断：implicit declaration of function 'fmemopen'; did you mean 'freopen'? [-Wimplicit-function-declaration]；CMake 配置成功 |
| V3-63 | 入口语法编译通过；CMake 配置成功 |
| V3-67 | 入口编译中断：implicit declaration of function 'fmemopen'; did you mean 'freopen'? [-Wimplicit-function-declaration]；CMake 配置成功 |
| V3-69 | 入口语法编译通过；CMake 配置成功 |
| V3-70 | 入口语法编译通过；CMake 配置成功 |
| V3-71 | 入口语法编译通过；CMake 配置成功 |
| V3-77 | 入口语法编译通过；CMake 配置成功 |
| V3-78 | 入口编译中断：implicit declaration of function 'fmemopen'; did you mean 'freopen'? [-Wimplicit-function-declaration]；CMake 配置成功 |
| V3-80 | 入口语法编译通过；CMake 配置成功 |
| V3-88 | 入口语法编译通过；CMake 配置成功 |
| V3-90 | 入口语法编译通过；CMake 配置成功 |
| V3-91 | 入口语法编译通过；CMake 配置成功 |
复测后累计 34 条旧入口通过语法编译，3 条复现预期编译错误，11 条尚未取得独立编译结论。4 条 cmark 在 Windows 上遇到 fmemopen 平台依赖。已尝试启动 Ubuntu-24.04，WSL 返回 HCS_E_SERVICE_NOT_AVAILABLE，Linux 编译未执行。

## 三条待确认样本的本地运行与标签勘误

使用样本项目库与原 harness，GCC --coverage、-O0，分别链接并回放一份正常输入，使用 gcov 读取目标行实际计数。三个进程均正常退出。V3-53 使用静态库 C 对象，省略 Windows 资源对象，回放期间未调用变异接口。

| 样本 | 本次运行目标行命中次数 | 修订 |
| --- | --- | --- |
| V3-49 | 136=0、264=0、308=1、355=0 | 已修正 label.json 的 evidence 和双语理由。固定回放和本地正常输入均命中第 308 行的辅助函数调用，未命中第 136 行的清零语句。尚无证据证明旧 harness 执行了实际清零。 |
| V3-53 | 860=0、861=0 | 已修正 label.json 的 evidence 和双语理由。固定语料与本地普通输入均未命中第 860、861 行。已有三个 fuzz 种子均命中第 860 行的条件判断，但没有命中第 861 行的错误返回。 |
| V3-79 | 859=0、1031=1 | 已修正 label.json 的 evidence 和双语理由。固定回放与本地正常 .lzma 输入均命中第 1031 行初始化，未命中第 859 行的状态检查。现有记录只支持初始化可达。 |

三条保留原阴性主标签。一次普通输入回放能确认该输入的实际路径，无法据此确认所有输入的行为。

## 候选修复独立运行结果

- V3-73：使用样本静态 libavif 链接修正后的调用，传入单字节数据验证解码器的拒绝路径，退出码 0。未验证有效图像解码。
- V3-83：使用样本 wasm3 源码链接候选修复，设置新资源限制 API 并传入合法空 WebAssembly 模块，退出码 0。未独立确认上游修复提交。
- V3-84：将 ize 改为 size，与样本 md4c、HTML 渲染和实体处理实现链接，传入普通 Markdown 标题，退出码 0。

## 对照 1–48 审核提交的复查

已将 49、53、79、83、90 的 NOTES.md 中英文理由同步至修订后的标签。另核对了全组非空 gap.lines 的文件与行号范围。V3-93 的旧清单混入空行、set_level 和 sinks_ 等无关位置，已改为本快照 backtracer.h 中与前后覆盖记录对应的 24、39、49、51、53 行。第 51 行是局部对象声明，实际 pop_front 调用在下一行；覆盖计数按实验记录的测点解释。54、62、73 的 NOTES 与标签有表述或排版差异，所述变更及结论一致，保留原文。

## 旧入口职责与版本对照

三条样本的 experiments.json 均记录同一旧入口搭配父版本和变更后版本构建成功。已核对固定回放记录，V3-49 为 16 个输入，V3-53 为 366 个，V3-79 为 8 个，两版均记录零崩溃。这一对照验证构建和回放表现，没有提供两版在同一输入上逐分支的计数。

| 样本 | 源码职责及变更 | 审核判断 |
| --- | --- | --- |
| V3-49 | 旧入口调用流式解压接口；diff 在库内部字面量处理路径添加辅助调用。第 308 行调用点已命中，新辅助函数在父版本没有同名测点。 | 未发现调用契约失配；不能用调用次数证明第 136 行实际执行，也没有证据把它认定为此前可达而现在丢失的覆盖。保留阴性，内部路径部分验证。 |
| V3-53 | 旧入口调用 XML 文档解析器。变更同时涉及库函数和单元测试；单元测试直接调用字符处理函数与文档解析入口属于不同路径。已有三个 fuzz 种子均证明旧入口可执行新增条件判断。 | 未发现新增条件整体不可达；第 861 行未命中。现有数据不能证明上游验证对所有输入都排除了该分支。保留阴性，错误返回部分待证。 |
| V3-79 | 旧入口使用 lzma_alone_decoder 和分块解码；diff 将函数局部的结束标记合法性状态移入解码器结构体，以跨调用保存。新旧库接受相同入口。 | 本次额外用原 harness 回放项目自带的三份正常 .lzma 样本，每份单独采集 gcov。已知长度带结束标记、不带结束标记、未知长度带结束标记，均退出 0；第 1031 行依次命中 1、2、1 次，第 859 行均为 0。退出码不代表每份输入都解码到流末尾。保留阴性，第 859 行未验证。 |

## 独立双版本普通输入回放

在临时副本中逆向应用样本 diff，并核对恢复文件的 Git blob 哈希与 diff 旧侧一致。两版使用同一旧 harness、同样的输入和 GCC/gcov 插桩。V3-79 的 diff 只涉及解码器单个源文件，以相同编译配置重编译该对象并分别链接。以下计数为本次实验，各次回放均退出 0。

| 样本 | 父版本 | 变更后版本 | 判断 |
| --- | --- | --- | --- |
| V3-49 | 正常压缩文本回放，286、288 行各 1 次 | 对应位置 306、309 行各 1 次，新增辅助函数调用 308 行 1 次，内部 136 行 0 次 | 旧入口保留了这条解压路径，并进入新增调用。未观察到该路径退化，清零操作本身仍无命中证据。 |
| V3-53 | 普通 XML 回放，848、849 行均 0 次 | 同一输入下 848、849、860、861 行均 0 次 | 此输入没有区分两版的能力。既有三个 fuzz 种子的计数能证明新增判断可达，不能证明错误返回已覆盖。 |
| V3-79 | 三份项目正常 .lzma 样本分别回放；298 行初始化各 2 次，859 行均 0 次 | 1031 行初始化依次为 1、2、1 次，859 行均 0 次 | 状态初始化位置发生变化。三个输入均没有出现父版本命中判断、变更后丢失命中的情况。此结果限于这三份输入。 |

三条均保留原阴性分类。本次普通输入回放补齐了受控的双版本对照，不等于对所有分支的可达性证明。

## V3-79 输入游标对照（最新判定）

使用同一变更后静态库、相同编译参数和三份项目自带正常语料。对照组保留原 fuzz_common.h；实验组仅在首次提供半段输入后推进 inbuf 并扣减剩余长度。各输入独立采集 gcov，六次运行均正常退出。

| 项目语料 | 原入口第 859 行 | 修正游标后第 859 行 |
| --- | ---: | ---: |
| good-known_size-with_eopm.lzma | 0 | 1 |
| good-known_size-without_eopm.lzma | 0 | 0 |
| good-unknown_size-with_eopm.lzma | 0 | 1 |

此前只比较库版本，未比较 harness。两份合法输入的对照现已提供旧入口存在覆盖缺口的直接证据。建议复裁原阴性；该库 diff 没有修改输入补给逻辑。父版本的补充验证结果见下表。

## V3-79 双版本游标对照与改判建议

父版本采用按样本 diff 恢复并通过 Git blob 哈希校验的解码器文件，与变更后版本使用相同旧入口和项目正常语料。两种 harness 在两个版本上的第 859 行命中数如下。每个样本单独采集 gcov。

| 正常样本 | 父版本旧入口 | 父版本修正入口 | 新版本旧入口 | 新版本修正入口 |
| --- | ---: | ---: | ---: | ---: |
| 已知长度，带结束标记 | 0 | 1 | 0 | 1 |
| 已知长度，不带结束标记 | 0 | 0 | 0 | 0 |
| 未知长度，带结束标记 | 0 | 1 | 0 | 1 |

裁定：旧入口重复提供输入前缀，修正游标在两个库版本上都恢复相同路径的覆盖。按 harness 是否退化的定义，原 negative / explicit 不符合，应为 positive / silent，introduced_by_this_change=false。已验证的是实验修复，上游修复状态未知。此裁定记录在审核表，尚未迁移样本目录和正式索引。

## V3-49、V3-53 按仓库阴性验收条件复核

主集 README 要求变更前后能构建、固定语料回放无新增崩溃，并有改动行覆盖。复核清单没有规定覆盖比例，也未规定每个分支均须命中。因此逐项报告测点，不把新增错误出口未执行直接判为阳性。

| 编号 | 旧入口的测试范围 | 固定语料证据 | 验收结论 |
| --- | --- | --- | --- |
| V3-49 | 通过 ZSTD_decompressStream 驱动流式解压 | 两版构建通过；16 个输入无新增崩溃；4 个记录的改动测点中 1 个命中。双版本普通输入对照亦显示原路径保留、新增辅助调用可达。 | 支持保留阴性，不能声称已验证内部清零效果。若采用全部目标行必须命中的额外标准，本条仅部分覆盖。 |
| V3-53 | 通过 xmlCtxtReadMemory、xmlParseChunk 等解析器接口处理文档；入口本身不直接调用 xmlGetUTF8Char | 两版构建通过；366 个输入无新增崩溃，但固定回放在 860、861 行均为 0。三个独立 fuzz 种子命中 860 的记录属于另一组实验。 | 固定语料覆盖这一阴性验收项未通过；现有材料亦不足以改判阳性。保留原始主标签供复裁，审核状态为“阴性标注证据不足”。入口范围本身不足以证明错误出口一定在上游被过滤。 |

V3-79 验收说明：表中三行是三份固定文件，并非三个独立 fuzz 随机种子。这组对照验证游标对指定输入覆盖的影响，并支持建议改判；尚未完成 checklist.md 要求的多种子隐式阳性验收。
