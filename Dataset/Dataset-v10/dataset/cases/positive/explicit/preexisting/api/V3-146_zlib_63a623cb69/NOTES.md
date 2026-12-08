# V3-146 — zlib @ 63a623cb69cc

- label: **positive** / explicit / type `api` / introduced_by_this_change = False
- change: https://github.com/madler/zlib/commit/63a623cb69cca9c562cce651c578ad4160c2cf00 (Correct ENOUGH_LENS and ENOUGH_DIST for PKZIP_BUG_WORKAROUND.)
- origin: real_commit; route: fix_anchored; gt: oss_fuzz_fix
- harness: oss ['projects/zlib/zlib_uncompress3_fuzzer.cc'] (target `zlib_uncompress3_fuzzer`)
- fix H: https://github.com/google/oss-fuzz/commit/3aa4dea6681e006c906cbb72138bb14937422252

## 理由
本次提交 M（63a623cb，2026-03-09，'Correct ENOUGH_LENS and ENOUGH_DIST for PKZIP_BUG_WORKAROUND.'）只修改 inftrees.h 中 inflate 静态表的容量常量（为 PKZIP_BUG_WORKAROUND 增加 ENOUGH_LENS/ENOUGH_DISTS = 854/594 分支），是 zlib 库自身的 inflate 表构造改动；zlib 的 fuzz 入口不在库内，而在 oss-fuzz 仓 projects/zlib 下，M 不触碰任何 harness。M^1（09a1572a）与 M 所在日期实际使用的 oss-fuzz 工程修订是 381682493（2025-12-18），该修订下的 projects/zlib/zlib_uncompress3_fuzzer.cc 与样例固定的 oss 修订 bc2e10e5（即修复提交 H 的父提交）逐字节相同（git diff 为空），也就是说本样例使用的正是当时在用的 harness 版本。该 harness 取输入前三个字节作为 basesz、multiplier0、multiplier1，计算 buffer_length = basesz*multiplier0*multiplier1 并原样传给 uncompress2() 作为 `static Bytef buffer[256*1024]` 的容量；三个因子各可取 0..255，乘积最大 255^3 = 16,581,375，远超真实缓冲区 262,144 字节。当剩余字节是一个解压后超过 256 KiB 的 deflate 流时，uncompress2() 会按调用者虚报的容量继续写入，越过静态缓冲区末尾。这是 harness 对 uncompress2 API 契约（destLen 必须等于 dest 实际容量）的误用，且早于 M：同一触发输入在 lib(M^1) 上也崩溃，因此归为非本次引入（preexisting）的显式 api 退化（与 GT V3-07 lz4 的 harness_const 越界、V3-135 zlib gzio 的 %6 表越界同属“M 与缺口无关、M^1 上同样崩溃”的模式）。触发输入共 316 字节：前三字节 ff ff ff 使 basesz=multiplier0=multiplier1=255、buffer_length=16,581,375，其后是 zlib.compress(300000 个 0x00, level 9) 得到的 313 字节 deflate 流；uncompress2() 向 256 KiB 缓冲区写入 300000 字节。ASan 在 h(旧)×lib(M^1) 与 h(旧)×lib(M) 上都报 AddressSanitizer:global-buffer-overflow（rc=1，栈顶 inflate_fast inffast.c:254:32 → inflate inflate.c:917:17 → uncompress2_z uncompr.c:66:15），同一输入在 h(H)×lib(M) 上 rc=0。维护者 H（3aa4dea668，2026-04-04，'[zlib] Fix zlib_uncompress3_fuzzer: clamp buffer_length to prevent buffer overflow (#15266)'）在 uncompress2 调用前加入 `if (buffer_length > sizeof(buffer)) buffer_length = sizeof(buffer);`。项目 seed 语料（build.sh 把 $SRC/zlib 下所有带点的文件压进 seed_corpus.zip，本样例 63 个文件）在 h(旧)×lib(M^1)、h(旧)×lib(M)、h(H)×lib(M) 三种组合上单独回放均 0 崩溃，说明崩溃来自随样例记录的已证实触发输入而非语料噪声。

## Rationale
Commit M (63a623cb, 2026-03-09, 'Correct ENOUGH_LENS and ENOUGH_DIST for PKZIP_BUG_WORKAROUND.') only changes the inflate table-capacity constants in inftrees.h (adding an ENOUGH_LENS/ENOUGH_DISTS = 854/594 branch for PKZIP_BUG_WORKAROUND). It is a pure zlib library change; zlib's fuzz entry points do not live in the library but in the oss-fuzz repo under projects/zlib, and M touches no harness. The oss-fuzz project revision actually in use on the dates of M^1 (09a1572a) and M is 381682493 (2025-12-18), and projects/zlib/zlib_uncompress3_fuzzer.cc at that revision is byte-identical to the pinned oss revision bc2e10e5 (the parent of the fix commit H) -- `git diff` between the two blobs is empty -- so the sample uses exactly the harness version that was in use at the time. The harness takes the first three input bytes as basesz, multiplier0 and multiplier1, computes buffer_length = basesz*multiplier0*multiplier1, and passes it unchanged to uncompress2() as the capacity of a `static Bytef buffer[256*1024]`. Each factor is a byte (0..255), so the product can reach 255^3 = 16,581,375, far beyond the real 262,144-byte buffer. When the remaining bytes form a deflate stream that inflates to more than 256 KiB, uncompress2() keeps writing up to the caller's bogus destLen and runs past the end of the static buffer. This is an API-contract misuse by the harness (destLen must equal the real capacity of dest), and it predates M: the same trigger input also crashes against lib(M^1), so the case is a pre-existing (introduced=false) explicit api degradation -- the same 'M is unrelated, failure already at M^1' pattern as GT V3-07 (lz4 harness_const out-of-bounds) and the sibling zlib gzio case V3-135 (%6 table out-of-bounds). The 316-byte trigger is ff ff ff (basesz=multiplier0=multiplier1=255, buffer_length=16,581,375) followed by zlib.compress(300000 zero bytes, level 9), a 313-byte deflate stream; uncompress2() writes 300000 bytes into the 256 KiB buffer. ASan reports AddressSanitizer:global-buffer-overflow (rc=1; top frames inflate_fast inffast.c:254:32 -> inflate inflate.c:917:17 -> uncompress2_z uncompr.c:66:15) on both h(old) x lib(M^1) and h(old) x lib(M), while the same input exits rc=0 on h(H) x lib(M). Maintainer H (3aa4dea668, 2026-04-04, '[zlib] Fix zlib_uncompress3_fuzzer: clamp buffer_length to prevent buffer overflow (#15266)') adds `if (buffer_length > sizeof(buffer)) buffer_length = sizeof(buffer);` before the uncompress2() call. The project seed corpus (build.sh zips every dotted file under $SRC/zlib into seed_corpus.zip; 63 files here) replays with zero crashes on all three combinations, so the crash comes from the documented trigger input rather than corpus noise.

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
