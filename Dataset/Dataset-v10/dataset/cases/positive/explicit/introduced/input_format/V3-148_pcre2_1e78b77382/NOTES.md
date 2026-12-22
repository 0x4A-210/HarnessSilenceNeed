# V3-148 — pcre2 @ 1e78b773 (variable-length lookbehinds)

- label: **positive** / explicit / type `input_format` / introduced_by_this_change = True
- M: `1e78b77382564b4cc9991e486652d4b105d8ee35` (Code for variable-length lookbehinds)
- M^1: `7cc9d63fd9145d78fd0208ebb901e66fe80f4317`
- H (maintainer fix, ClusterFuzz 61269): `fb1c7d27db09a4d0a2b6e1486c4f1a4d332e8b8c`
- harness: intree `src/pcre2_fuzzsupport.c` (target `pcre2_fuzzer`), pinned at M^1
- explicit_signal: **runtime_failure_on_replay** (ASan heap-buffer-overflow)
- trigger: `verification/trigger_V3-148_pcre2_lookbehind_groupinfo.bin` (8-byte options + `(?<=`+`()`×130+`a)`)

## 理由
本次提交 M(pcre2 1e78b773，2023-08-06，‘Code for variable-length lookbehinds’)新增变长回顾(variable-length lookbehind)支持，并为此在 pcre2_compile 里加了一个预扫描：当 pattern 含回顾时，用 cb.groupinfo 缓存各捕获组的最小/最大长度(check_lookbehinds→set_lookbehind_lengths→get_grouplength)。当捕获组数 bracount ≥ GROUPINFO_DEFAULT_SIZE/2(=128)时改用堆分配，但本次新代码把大小写成 (2*bracount+1)*4 字节、比所需的 2*(bracount+1) 少一格；get_grouplength 对最高组号 bracount 写 groupinfo[2*bracount+1] 时越界。这是本次 M 引入、针对特定输入 pattern 语法(回顾内含 ≥128 个捕获组)的解码期崩溃：钉住的 in-tree fuzz harness src/pcre2_fuzzsupport.c 把 fuzz 字节当作 pattern 交给 pcre2_compile。回放一个构造输入(8 字节 options + pattern `(?<=` + `()`×130 + `a)`)时，lib(M) 在 pcre2_compile.c:9278 get_grouplength 触发 ASan heap-buffer-overflow(WRITE size 4)；lib(M^1=7cc9d63f) 没有该 groupinfo 预扫描(定长回顾走旧路径)，同一输入正常编译、无崩溃。两天后作者 Philip Hazel 在 H(fb1c7d27，ClusterFuzz 61269)把分配改为 2*(bracount+1) 修复；实测 lib(H) 对同一输入不再崩溃。属本次引入、经回放崩溃暴露的显式 input_format 阳性：退化来自库对输入 pattern 语法(回顾长度计算)的处理，而非任何 harness 调用的 API 签名变化。实测工具链为数据集 clang-18 + ASan。

## Rationale
Commit M (pcre2 1e78b773, 2023-08-06, ‘Code for variable-length lookbehinds’) adds variable-length lookbehind support and, for it, a pre-scan in pcre2_compile: when the pattern contains a lookbehind, cb.groupinfo caches each capturing group’s min/max length (check_lookbehinds→set_lookbehind_lengths→get_grouplength). When the capture count bracount ≥ GROUPINFO_DEFAULT_SIZE/2 (=128) it switches to a heap allocation, but the new code sizes it (2*bracount+1)*4 bytes — one element short of the required 2*(bracount+1); get_grouplength writes groupinfo[2*bracount+1] for the highest group number bracount, overflowing the buffer. This is a decode-time crash introduced by M, specific to an input pattern syntax (a lookbehind containing ≥128 capturing groups): the pinned in-tree fuzz harness src/pcre2_fuzzsupport.c hands the fuzz bytes to pcre2_compile as the pattern. Replaying a constructed input (8-byte options + pattern `(?<=` + `()`x130 + `a)`), lib(M) triggers an ASan heap-buffer-overflow (WRITE size 4) at get_grouplength pcre2_compile.c:9278; lib(M^1=7cc9d63f) has no such groupinfo pre-scan (fixed-length lookbehinds take the old path) and compiles the same input cleanly. Two days later the author fixed it in H (fb1c7d27, ClusterFuzz 61269) by allocating 2*(bracount+1); lib(H) no longer crashes on the same input. An introduced, explicit input_format positive surfaced by a replay crash: the degradation comes from how the library processes the input pattern syntax (lookbehind length computation), not from any signature change of an API the harness calls. Measured with the dataset clang-18 + ASan toolchain.

## 为何是 input_format 而非 api
崩溃发生在处理输入 pattern 的回顾语法时(get_grouplength/check_lookbehinds)，pcre2_compile 等 harness 调用的 API 签名完全未变；变的是库对‘可接受输入语法’的处理，故归 input_format。
