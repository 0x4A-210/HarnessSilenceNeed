# V3-178 — zlib @ 51b2667cb4e0

- label: **positive** / explicit / type `mix` ['lifecycle', 'input_format'] / introduced_by_this_change = False
- change: https://github.com/madler/zlib/commit/51b2667cb4e02a583a8be55abd995421dccbfec0 (Correct errno symbol in zlib.h comment.)
- origin: real_commit; route: fix_anchored; gt: oss_fuzz_fix
- harness: oss ['projects/zlib/gzio_fuzzer.c'] (target `gzio_fuzzer`)
- fix H: https://github.com/google/oss-fuzz/commit/ef7a171fd4180d9137d26c36d8b603baf3a251a2

## 理由
本样例是非本次引入（preexisting）的显式 mix 退化，两个组件都在 OSS-Fuzz 的 projects/zlib/gzio_fuzzer.c 里，且互相独立。其一（lifecycle）：操作 switch 的 case 21 对用 fuzzer 选定 mode（如 'w'/'a'/'r+'）打开的 gzFile 调用 gzclose_r(file)——该函数只保证正确处理只读句柄，写模式下不会释放写侧状态与底层 FILE*/描述符，于是每个走到该分支的输入都泄漏；LeakSanitizer 报 direct leak，进程 rc=77。其二（input_format）：case 4（gzseek）声明 `int whences[5] = {SEEK_CUR, SEEK_SET, SEEK_END, 18};`，却用 `whences[(*data++) % 6]` 取下标——模 6 大于数组长度 5，操作数字节值 ≡5 (mod 6) 时越界读一个元素，ASan 报 global-buffer-overflow（rc=1）。这是『fuzz 字节 → 程序操作数』的映射范围错配（模数与被索引数组长度不一致）。维护者 H（ef7a171fd，2026-04-24，'zlib: fix bugs in harness'，修 oss-fuzz issue 15383）只改两行：%6→%5、gzclose_r→gzclose，因此两个组件都必须修。本样例 M=51b2667（2026-03-23，'Correct errno symbol in zlib.h comment'）只改 zlib.h 注释，父提交 M^1=f9dd600 也只是注释清理，与 harness 缺陷无关；缺陷在 M^1 上同样存在，故 introduced=false。实测（separate 回放，手构触发输入）：h(旧)×lib(M^1) 与 h(旧)×lib(M) 均为 close_r_write=LeakSanitizer、whences_oob=global-buffer-overflow；h(H)×lib(M) 两者皆 ok。M 时 oss-fuzz 生效的 gzio_fuzzer.c（381682493）与 H^1 版本逐字节相同。

## Rationale
This is a pre-existing explicit mix degradation with two independent components, both inside OSS-Fuzz's projects/zlib/gzio_fuzzer.c. Component one (lifecycle): case 21 of the operation switch calls gzclose_r(file) on a gzFile opened with the fuzzer-chosen mode ('w'/'a'/'r+'); gzclose_r is only correct for read handles, and in write mode it does not release the write-side state or the underlying FILE*/descriptor, so every input reaching that branch leaks. LeakSanitizer reports a direct leak and the process exits rc=77. Component two (input_format): case 4 (gzseek) declares `int whences[5] = {SEEK_CUR, SEEK_SET, SEEK_END, 18};` but indexes it with `whences[(*data++) % 6]`; the modulo range (6) exceeds the array length (5), so an operand byte equal to 5 mod 6 reads one element past the array -- an ASan global-buffer-overflow (rc=1). This is a fuzz-byte-to-operand mapping error: the modulus does not match the indexed array. Maintainer H (ef7a171fd, 2026-04-24, 'zlib: fix bugs in harness', fixes oss-fuzz issue 15383) changes exactly those two lines (%6 -> %5 and gzclose_r -> gzclose), so both components must be fixed. M = 51b2667 (2026-03-23, 'Correct errno symbol in zlib.h comment') only touches a zlib.h comment and M^1 = f9dd600 is likewise a comment cleanup, so the failures are unrelated to this diff and already present at M^1 (introduced = false). Measured with separate ASan replay on hand-built triggers: h(old) x lib(M^1) and h(old) x lib(M) both give close_r_write = LeakSanitizer and whences_oob = global-buffer-overflow; h(H) x lib(M) gives ok for both. The oss-fuzz gzio_fuzzer.c in effect at date(M) (38168249308b) is byte-identical to the ef7a171fd^1 version.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok",
  "h(fix) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 65,
  "crashes_lib_parent": 2,
  "crashes_lib_M": 2,
  "crashes_fixed_harness_lib_M": 0
 },
 "explicit_signal": "runtime_failure_on_replay"
}
```
