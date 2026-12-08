# V3-135 — zlib @ 5c47755331cb

- label: **positive** / explicit / type `state` / introduced_by_this_change = False
- change: https://github.com/madler/zlib/commit/5c47755331cb7354133b82f357ed767578c95649 (Check for invalid NULL pointer inputs to zlib operations.)
- origin: real_commit; route: fix_anchored; gt: oss_fuzz_fix
- harness: oss ['projects/zlib/gzio_fuzzer.c'] (target `gzio_fuzzer`)
- fix H: https://github.com/google/oss-fuzz/commit/ef7a171fd4180d9137d26c36d8b603baf3a251a2

## 理由
本次提交 M（5c477553，2026-02-11，'Check for invalid NULL pointer inputs to zlib operations.'）是 zlib 库自身的入参加固：compress.c 与 uncompr.c 各增加 4 行 NULL 检查，gzlib.c 把 `if (path == NULL)` 改成 `if (path == NULL || mode == NULL)`；M 不触碰任何 fuzz harness（zlib 的 fuzz 入口不在库里，而在 oss-fuzz 仓 projects/zlib）。本样例 M^1（d37e27ee，2026-02-10 'Reduce warnings in contrib/minizip.'）和 M 所在日期实际使用的 oss-fuzz 工程修订是 381682493（2025-12-18），该修订下的 projects/zlib/gzio_fuzzer.c 与样例固定的 oss 修订 0e36620（即修复提交 H 的父提交）逐字节相同（git diff 为空），也就是说本样例使用的正是当时在用的 harness 版本。该 harness 是一个“首字节决定 gzopen mode + 两个链式 I/O 操作”的驱动器：每个操作字节 %26 选择操作码；操作码 4（gzseek）用 5 元素表 `int whences[5] = {SEEK_CUR, SEEK_SET, SEEK_END, 18};` 查 whence，却用 `whences[(*data++)%6]` 索引，%6 可取到 5，越界读取表外元素；操作码 21 则不论文件以读模式还是写模式打开都用 `gzclose_r(file)` 关闭。这是 harness 自身的状态/记账缺陷，且早于 M：同一输入在 lib(M^1) 上也崩溃，因此归为非本次引入（preexisting）的显式 state 退化；GT 中同类样例（V3-13 flac）同样是“M 与本缺口无关、同一回放在 M^1 上也会 abort”。构造的 4 字节输入 00 77 04 05 的走法：首字节 0x00 → mode_sz = (0x00|2)&0xF = 2，mode 字符串为 'w'；0x77=119 → 119%26=15，操作码 15（gzdirect，无操作数）；0x04 → 操作码 4（gzseek），操作数 0x05 → 5%6=5 → 越界读 whences[5]。ASan 在 h(旧)×lib(M^1) 与 h(旧)×lib(M) 上都报 AddressSanitizer:global-buffer-overflow（rc=1），栈顶 LLVMFuzzerTestOneInput gzio_fuzzer.c:81:46；同一输入在 h(H)×lib(M) 上 rc=0。zlib 的 seed 语料（build.sh 把 $SRC/zlib 下所有带点的文件压进 seed_corpus.zip，本样例为 63 个文件）在 h(旧)×lib(M^1)、h(旧)×lib(M)、h(H)×lib(M) 三种组合上单独回放均 0 崩溃，说明崩溃来自随样例记录的已证实触发输入而非语料噪声。维护者 H（ef7a171fd，2026-04-24，'zlib: fix bugs in harness (#15405)'，修复 oss-fuzz issue 15383）只改 projects/zlib/gzio_fuzzer.c 两行：`whences[(*data++)%6]` → `whences[(*data++)%5]`、`gzclose_r(file)` → `gzclose(file)`；打上该修复后触发输入不再崩溃。

## Rationale
Commit M (5c477553, 2026-02-11, 'Check for invalid NULL pointer inputs to zlib operations.') is a library-side hardening commit: compress.c and uncompr.c each gain four lines of NULL-input checks and gzlib.c changes `if (path == NULL)` to `if (path == NULL || mode == NULL)`. M touches no fuzz harness (zlib's fuzz entry points live in the oss-fuzz repo under projects/zlib, not in the library). The oss-fuzz project revision actually in use on the dates of M^1 (d37e27ee, 2026-02-10, 'Reduce warnings in contrib/minizip.') and M is 381682493 (2025-12-18), and projects/zlib/gzio_fuzzer.c at that revision is byte-identical to the pinned oss revision 0e36620 (the parent of the fix commit H) -- `git diff` between the two is empty -- so the sample uses exactly the harness version that was in use at the time. The harness drives gzopen with a mode taken from the first byte and then decodes two chained I/O operations, each opcode being byte % 26. Case 4 (gzseek) looks up the whence argument in a 5-element table `int whences[5] = {SEEK_CUR, SEEK_SET, SEEK_END, 18};` but indexes it with `whences[(*data++)%6]`; %6 can yield 5, reading one element past the table. Case 21 closes the gzFile with the read-side API `gzclose_r(file)` even when the random mode opened it for writing. The crash is therefore a pre-existing harness state/bookkeeping defect, not caused by M: the same input also crashes against lib(M^1), which is the GT preexisting pattern (cf. V3-13 flac, where M is unrelated and the same replay aborts at M^1). The 4-byte input 00 77 04 05 decodes as: first byte 0x00 -> mode_sz = (0x00|2)&0xF = 2, so the mode string is 'w'; 0x77 = 119 -> 119%26 = 15, opcode 15 (gzdirect, no operand); 0x04 -> opcode 4 (gzseek) with operand 0x05 -> 5%6 = 5 -> out-of-bounds read of whences[5]. ASan reports AddressSanitizer:global-buffer-overflow (rc=1) at LLVMFuzzerTestOneInput gzio_fuzzer.c:81:46 on both h(old) x lib(M^1) and h(old) x lib(M), while the same input exits rc=0 on h(H) x lib(M). The zlib seed corpus (build.sh zips every dotted file under $SRC/zlib into seed_corpus.zip; 63 files here) replays with zero crashes on all three combinations, so the crash comes from the documented trigger input rather than corpus noise. Maintainer H (ef7a171fd, 2026-04-24, 'zlib: fix bugs in harness (#15405)', fixes oss-fuzz issue 15383) changes exactly two lines of projects/zlib/gzio_fuzzer.c: `whences[(*data++)%6]` -> `whences[(*data++)%5]` and `gzclose_r(file)` -> `gzclose(file)`; with that fix the trigger no longer crashes.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok",
  "h(fix) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 64,
  "crashes_lib_parent": 1,
  "crashes_lib_M": 1,
  "crashes_fixed_harness_lib_M": 0
 },
 "explicit_signal": "runtime_failure_on_replay"
}
```
