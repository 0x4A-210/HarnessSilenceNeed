# V3-150 — giflib @ ee776f920f14

- label: **positive** / silent / type `state` / introduced_by_this_change = False
- M: `ee776f920f144262f938738619a69e7d0af8e1ca`  (Address SF bug #103: GIFLIB 5.1.4: DGifSlurp fails on empty comment.)
- M^1: `86773eca8f80fdf7e2a760487dbd16db34b871ff`
- H: `c205defe5f006c6675bfae539deb00bd2e89d44e` (OSS-Fuzz harness fix)
- H^1: `e04fe0c39f06d5209b0dc0f3f6318cd517c9889c` (old harness revision)
- source: `input/source/` = 129 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/giflib/dgif_target.c`, `projects/giflib/build.sh` (target `dgif_target`)

## 理由
OSS-Fuzz 旧 dgif_target.c 的 stub_input_reader 只 memcpy 数据、不推进 gifData、不减少 gifLen，DGifSlurp 每个 block 都拿到同样的开头字节，解析很快失败或提前结束。H（c205defe5，2019-02-16，标题即 “Fix bug in test harness that led to low coverage”）让回调推进游标并在 EOF 返回 0，同时删掉把 GIF 写到 stdout 的 sponge()。用 gcov 实测 dgif_lib.c：旧 harness 在 8 个真实 GIF 上有 503 行未执行，修复后降到 290 行；DGifGetImageHeader/DGifGetImageDesc 等整段路径由 0 变为命中。该缺陷是 harness 自身状态错误，与本次库变更 M 无关（M 只修空注释的 reader 逻辑），M^1 上同样低覆盖，故 introduced=false。隐式 state 退化。

## Rationale
The old OSS-Fuzz dgif_target.c has a stub_input_reader that memcpy's bytes but never advances gifData nor decreases gifLen, so DGifSlurp re-reads the same prefix for every block and fails early. H (c205defe5, 2019-02-16, titled 'Fix bug in test harness that led to low coverage') advances the cursor, returns 0 at EOF, and removes the unrelated sponge()/EGifSpew stdout path. gcov on dgif_lib.c over eight real GIFs: 503 unexecuted lines with the old harness vs 290 with the fix; DGifGetImageHeader/DGifGetImageDesc go from 0 hits to executed. The defect is harness state misuse, unrelated to M (which only fixes empty-comment reading); the same low coverage holds on M^1, hence introduced=false. Silent state degradation.

## 证据
- H^1 stub_input_reader: memcpy(gifByteType, gud->gifData, read_len) with no gifData += / gifLen -= ; H adds both and an EOF check
- H^1 also calls sponge() -> EGifOpenFileHandle(1) writing GIF output to stdout; H removes it
- gcov dgif_lib.c over 8 GIFs from the giflib tree: old 503 unexecuted lines, fixed 290; DGifGetImageHeader (356-416) and DGifGetImageDesc (424+) are 0-hit in old, 8-hit in fixed
- On lib(M^1) the old harness has 501 unexecuted dgif_lib.c lines, confirming the gap predates M

