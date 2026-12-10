# V3-125 — unbound @ bc703c91293f

- label: **positive** / explicit / type `state` / introduced_by_this_change = True
- change: https://github.com/NLnetLabs/unbound/commit/bc703c91293fa33b23a79e8499c2ef7b9933680d (- Fix lame server detection, for selfpointed glue records.   Thanks to Shuhan Zhang, Dan Li, and Baojun Liu from Tsinghua   University for the report.)
- origin: real_commit; route: ossfuzz_signal; gt: oss_fuzz_fix
- harness: oss ['projects/unbound/fuzz_1.c'] (target `fuzz_1_fuzzer`)
- fix H: https://github.com/google/oss-fuzz/commit/fc414cad2ab6f5d2fedeb83169c6a85ca285a8c4

## 理由
本次提交 M（bc703c912，Fix lame server detection, for selfpointed glue records）在迭代解析的 scrub 阶段新增『lame server』状态检测：scrub_message() 的签名从 8 个参数扩展为 11 个，新增 int* msg_lame_empty、int* msg_lame_referral 以及一个额外 int，用来把『空响应/推荐响应导致的 lame』状态回传给调用方；iter_resptype 也相应调整类型判定。这是解析器在半解析消息上维护/回传额外状态（lame 判定）的契约变化。unbound 的 oss-fuzz harness fuzz_1.c 自加入起就按旧的 8 参数形式调用 scrub_message(pkt,&msg,&qinfo_out,peter,reg,&env,&qstate,&ie)，因此 h(M^1)×lib(M) 编译失败（too few arguments to function call, expected 11, have 8），不产出任何 fuzzer；h(M^1)×lib(M^1) 正常构建。维护者随后在 oss-fuzz H（fc414cad2）把 fuzz_1.c/fuzz_4.c 的调用补上 msg_lame_empty/msg_lame_referral 与新参数，恢复构建。本样本为本次提交真实引入、可通过编译失败显著暴露的 state 阳性。

## Rationale
Commit M (bc703c912, 'Fix lame server detection, for selfpointed glue records') adds lame-server state detection in the iterative resolver's scrub stage: scrub_message()'s signature grows from 8 parameters to 11 by adding int* msg_lame_empty, int* msg_lame_referral and an extra int, so the lower layer can report 'lame due to empty/referral response' state back to the caller; iter_resptype's classification is adjusted accordingly. This is a change to the parser's contract for carrying/returning extra state (lame determination) on a half-parsed message. unbound's oss-fuzz harness fuzz_1.c has, since it was added, called scrub_message(pkt,&msg,&qinfo_out,peter,reg,&env,&qstate,&ie) with the old 8-argument form, so h(M^1) x lib(M) fails to compile ('too few arguments to function call, expected 11, have 8') and no fuzzer is produced, while h(M^1) x lib(M^1) builds. The maintainer then updated the call in fuzz_1.c/fuzz_4.c (oss-fuzz H fc414cad2) to pass msg_lame_empty/msg_lame_referral and the new argument, restoring the build. An introduced state positive surfaced by a compile failure.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "fail",
  "h(fix) x lib(M)": "ok"
 },
 "explicit_signal": "compile_failure"
}
```
