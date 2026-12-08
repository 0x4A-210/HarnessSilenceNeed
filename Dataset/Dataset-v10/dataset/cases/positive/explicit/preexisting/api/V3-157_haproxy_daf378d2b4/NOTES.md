# V3-157 — haproxy @ daf378d2b4bd

- label: **positive** / explicit / type `api` / introduced_by_this_change = False
- change: https://github.com/HAProxy/haproxy/commit/daf378d2b4bd11fa1bd3714b44d372eb0f3a755e (MEDIUM: Add set-headers-bin, add-headers-bin and del-headers-bin actions)
- origin: real_commit; route: fix_anchored; gt: oss_fuzz_fix
- harness: oss ['projects/haproxy/fuzz_cfg_parser.c'] (target `fuzz_cfg_parser`)
- fix H: https://github.com/google/oss-fuzz/commit/c52d3c7d7064b02f6760b74bbd07fab55fb4c10a

## 理由
本次提交 M（daf378d2b，2026-03-31，'MEDIUM: Add set-headers-bin, add-headers-bin and del-headers-bin actions'）在 cfgparse 体系内新增三个 HTTP 动作（src/http_act.c +370 行、include/haproxy/http.h +30 行、doc/configuration.txt +66 行），正是 fuzz_cfg_parser 通过 parse_cfg() 驱动的配置解析路径；haproxy 的 fuzz 入口不在库里，而在 oss-fuzz 仓 projects/haproxy 下，M 不触碰任何 harness。M^1（b134065e）与 M 所在日期实际使用的 oss-fuzz 工程修订是 ed23f8af（2026-03-26，'haproxy: add h1 parser fuzzer'），该修订下的 projects/haproxy/fuzz_cfg_parser.c 与样例固定的 oss 修订 35575428（即修复提交 H 的父提交）逐字节相同（diff 为空），也就是说本样例使用的正是当时在用的 harness 版本。该 harness 只构造 {filename="fuzzer", content=data, size=size} 的假 cfgfile（size < 50 直接返回），然后直接调用 parse_cfg()；它从不执行 haproxy 正常启动时的 init_trash_buffers()，而配置条件表达式的求值链 cfg_parse_cond_expr → cfg_parse_cond_and → cfg_parse_cond_term 会在 make_arg_list() 里把参数切分进全局 scratch 缓冲区 `trash`，此时 trash.area 为 NULL（BSS 零初始化）、trash.size 为 0，src/arg.c:226 解引用 NULL 指针，进程 SEGV。这是 harness 绕过库初始化 API 造成的误用，且早于 M：同一触发输入在 lib(M^1) 上也崩溃，因此归为非本次引入（preexisting）的显式 api 退化（与 GT V3-07 lz4、V3-135 zlib gzio 的“M 与缺口无关、M^1 上同样崩溃”模式一致）。触发输入是 fuzz_cfg_parser 在 M^1 上自行模糊得到的 51 字节配置文本：ffff_ff01 ffef7474 ff0a2e69 660a5bb4 ffff5b7a 47470a0a 0a0a0a2e 656c6966 22220976 65727369 6f6e5f61 746c6561 737400，其中 `\n.if\n` 开启条件块，随后 `\n.elif""\tversion_atleast` 让 cfg_parse_cond_term 去解析 `.elif` 的参数表并调用 make_arg_list。ASan 在 h(旧)×lib(M^1) 与 h(旧)×lib(M) 上都报 AddressSanitizer:SEGV（栈顶 make_arg_list src/arg.c:226:26 → cfg_parse_cond_term src/cfgcond.c:158:12 → cfg_parse_cond_and src/cfgcond.c:394:8 → cfg_parse_cond_expr src/cfgcond.c:467:8），同一输入在 h(H)×lib(M) 上 rc=0。维护者 H（c52d3c7d70，2026-04-01，'haproxy: fix false positive (#15277)'）在 fuzz_cfg_parser.c 中 `#include <haproxy/chunk.h>`、声明 `extern THREAD_LOCAL struct buffer trash`，并在首次调用时执行 `chunk_init(&trash, malloc(65536), 65536)`；提交注释明确写着 trash 是 make_arg_list 等代码使用的全局 scratch 缓冲区、正常启动由 init_trash_buffers() 初始化、fuzzer 跳过了完整初始化序列，因此要在此处一次性分配以避免 NULL 解引用。后续 d765b6f3d7（2026-04-06，'haproxy: fix false positives (#15306)'）把这个局部 chunk_init 换成 init_trash_buffers(1)/(0)，说明 trash/trash_buf1/trash_buf2 是一整组被 harness 漏初始化的全局缓冲区。

## Rationale
Commit M (daf378d2b, 2026-03-31, 'MEDIUM: Add set-headers-bin, add-headers-bin and del-headers-bin actions') adds three HTTP actions inside haproxy's cfgparse subsystem (src/http_act.c +370, include/haproxy/http.h +30, doc/configuration.txt +66), exactly the configuration-parsing path the fuzz_cfg_parser target drives through parse_cfg(). haproxy's fuzz entry points live in the oss-fuzz repo under projects/haproxy, not in the library, and M touches no harness. The oss-fuzz project revision actually in use on the dates of M^1 (b134065e) and M is ed23f8af (2026-03-26, 'haproxy: add h1 parser fuzzer'), and projects/haproxy/fuzz_cfg_parser.c at that revision is byte-identical to the pinned oss revision 35575428 (the parent of the fix commit H) -- `git diff` between the two blobs is empty -- so the sample uses exactly the harness version that was in use at the time. The harness only builds a synthetic cfgfile {filename="fuzzer", content=data, size=size} (returning early for size < 50) and calls parse_cfg() directly; it never runs haproxy's normal startup initialization init_trash_buffers(). The conditional-expression evaluator (cfg_parse_cond_expr -> cfg_parse_cond_and -> cfg_parse_cond_term) tokenizes arguments into the global scratch buffer `trash` via make_arg_list(), but `trash` is zero-initialized BSS here (trash.area == NULL, trash.size == 0), so src/arg.c:226 dereferences the NULL area and the process dies with SEGV. This is a harness misuse of the library's initialization API, and it predates M: the same trigger input also crashes against lib(M^1), so it is a pre-existing (introduced=false) explicit api degradation -- the same 'M is unrelated, failure already at M^1' pattern as GT V3-07 (lz4) and the sibling zlib gzio case V3-135. The trigger is a 51-byte configuration text that fuzz_cfg_parser itself generated on M^1: hex ffffff01ffef7474ff0a2e69660a5bb4ffff5b7a47470a0a0a0a0a2e656c696622220976657273696f6e5f61746c6561737400; the bytes `\n.if\n` open a conditional block and the trailing `\n.elif""\tversion_atleast` makes cfg_parse_cond_term tokenize the `.elif` argument list through make_arg_list(). ASan reports AddressSanitizer:SEGV (top frames make_arg_list src/arg.c:226:26 -> cfg_parse_cond_term src/cfgcond.c:158:12 -> cfg_parse_cond_and src/cfgcond.c:394:8 -> cfg_parse_cond_expr src/cfgcond.c:467:8) on both h(old) x lib(M^1) and h(old) x lib(M), while the same input exits rc=0 on h(H) x lib(M). Maintainer H (c52d3c7d70, 2026-04-01, 'haproxy: fix false positive (#15277)') includes <haproxy/chunk.h>, declares `extern THREAD_LOCAL struct buffer trash`, and performs `chunk_init(&trash, malloc(65536), 65536)` once; its commit comment states that trash is a global scratch buffer used throughout haproxy (e.g. in make_arg_list), that normal startup initializes it via init_trash_buffers(), but that the fuzzer bypasses the full init sequence, so it must be allocated here to avoid a NULL-pointer dereference. The follow-up d765b6f3d7 (2026-04-06, 'haproxy: fix false positives (#15306)') replaces that local chunk_init with init_trash_buffers(1)/(0), confirming that trash/trash_buf1/trash_buf2 are a family of globals the harness forgot to initialize.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok",
  "h(fix) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 16,
  "crashes_lib_parent": 1,
  "crashes_lib_M": 1,
  "crashes_fixed_harness_lib_M": 0
 },
 "explicit_signal": "runtime_failure_on_replay"
}
```
