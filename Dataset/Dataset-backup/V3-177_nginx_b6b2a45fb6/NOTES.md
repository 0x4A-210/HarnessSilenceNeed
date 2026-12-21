# V3-177 — nginx @ b6b2a45fb682

- label: **negative** / explicit / type `state` / introduced_by_this_change = null
- M: `b6b2a45fb682`  (Added r->response_sent flag.)
- M^1: `3c31d3f42129689c5d8837d94fad0e44db9129a8`
- source: `input/source/`；`change.diff` = `git diff --full-index M^1 M`
- harness: projects/nginx/fuzz/nginx_fuzzer.cc, projects/nginx/build.sh (target nginx_fuzzer)

## 理由
M（b6b2a45f，“Added r->response_sent flag”）仅给 ngx_http_request_s 增加位域 response_sent，并在 ngx_http_write_filter 发送完整响应时置 r->response_sent=1。在 M 的整棵源码树里，response_sent 只出现 3 处：1 处声明 + 2 处赋值，没有任何代码读取它。因此本次提交是“只写不读”的惰性标志，库在 M 与 M^1 的行为完全一致，不可能造成跨迭代状态残留或崩溃。原标注所述“新状态标志使手写 harness 的 finalize 失配而崩溃”，要到后续真正读取该标志的提交才可能成立，并非本次 M。重新编译 h(M^1)×lib(M) 并运行，无编译错误、无崩溃。harness 仍然充分，属阴性。原 H（631cb288）是针对后续行为的 harness 改写，并非由本次 M 引入，故 introduced 置空。

## Rationale
M (b6b2a45f, 'Added r->response_sent flag') only adds the response_sent bitfield to ngx_http_request_s and sets r->response_sent = 1 in ngx_http_write_filter when the full response has been sent. Across the whole source tree at M, response_sent appears in exactly three places: one declaration and two assignments; nothing reads it. The commit therefore adds a write-only, never-read flag, so the library behaves identically at M and M^1 and cannot cause stale state across iterations or a crash. The original claim ('the new state flag makes the hand-rolled harness finalization inconsistent and crash') could only hold at a later commit that actually reads the flag, not at this M. Rebuilding h(M^1) x lib(M) and running it produced no compile error and no crash. The harness stays adequate: a negative. The original H (631cb288) is a harness rework for later behaviour, not introduced by this M, so introduced is cleared.

## 重新判定 (2026-12-21)
原标注为 positive / explicit / introduced。经复核（人工读码 + 实际重编译 h(M^1)×lib(M) 并运行，无编译错误、无崩溃）改判为 **negative**：本次 M 对该 fuzzer 二进制没有可观测影响。原 H（`631cb2886ad414202c543e43a084cf60002795cf`）为与本次 M 无因果关系的 harness/健壮性修复，故已把 label 置为 negative、introduced/gap 置空、meta.H 置空。本样本已移入 Dataset-backup。
