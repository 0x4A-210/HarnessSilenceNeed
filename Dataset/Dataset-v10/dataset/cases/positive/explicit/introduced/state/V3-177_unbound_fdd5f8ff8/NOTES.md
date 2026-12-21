# V3-177 — unbound @ fdd5f8ff8

- label: **positive** / explicit / type `state` / introduced_by_this_change = True
- M: `fdd5f8ff835edb7af044bdab298f2f1fcd6431eb`  (- Fix to add EDE text when RRs have been removed due to length.)
- M^1: `63616a5fce838549b341aad9224c3382c08b82da`
- H: `a5078ad416cfa781426ac091309c17214781b12f` (OSS-Fuzz harness fix #11057)
- oss_rev (pinned harness): `cff2e3c70cb02d999155a6134a80f0ccaf7a8147`
- source: `input/source/` = M tree; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/unbound/fuzz_1.c` (target `fuzz_1_fuzzer`)

## 理由
本次提交 M(fdd5f8ff8,'Fix to add EDE text when RRs have been removed due to length')在 DNS 消息 scrub 阶段新增 EDE(RFC8914)错误文本回传:scrub_message() 的签名从 7 个参数扩展为 8 个,新增 struct module_qstate* qstate,用于在记录因长度被移除时设置 errinf 的 EDE 文本;scrub_sanitize 也相应多带 qstate。这是解析器在半解析 DNS 消息上维护/回传额外状态(EDE 错误信息)的契约变化。unbound 的 oss-fuzz harness fuzz_1.c(oss rev cff2e3c70)按旧的 7 参形式调用 scrub_message(pkt,&msg,&qinfo_out,peter,reg,&env,&ie),因此 h(M^1)×lib(M) 编译失败(too few arguments to function call, expected 8, have 7),不产出任何 fuzzer;h(M^1)×lib(M^1) 正常构建。维护者随后在 oss-fuzz H(a5078ad41,#11057,2023-10-02)把 fuzz_1.c/fuzz_4.c 的调用补上 &qstate,恢复构建。本样本为本次提交真实引入、可通过编译失败显著暴露的 state 阳性。(编译矩阵由本地 clang 自行构建验证。)

## Rationale
Commit M (fdd5f8ff8, 'Fix to add EDE text when RRs have been removed due to length') adds EDE (RFC8914) error-text reporting in the DNS message scrub stage: scrub_message()'s signature grows from 7 parameters to 8 by adding struct module_qstate* qstate, so the scrubber can set the errinf EDE text when records are removed due to length; scrub_sanitize carries qstate too. This changes the parser's contract for carrying/returning extra state (EDE error info) on a half-parsed DNS message. unbound's oss-fuzz harness fuzz_1.c (oss rev cff2e3c70) calls scrub_message with the old 7-argument form scrub_message(pkt,&msg,&qinfo_out,peter,reg,&env,&ie), so h(M^1) x lib(M) fails to compile ('too few arguments to function call, expected 8, have 7') and no fuzzer is produced, while h(M^1) x lib(M^1) builds. The maintainer then updated fuzz_1.c/fuzz_4.c in oss-fuzz H (a5078ad41, #11057, 2023-10-02) to pass &qstate, restoring the build. An introduced state positive surfaced by a compile failure. (Compile matrix verified by local clang builds.)
