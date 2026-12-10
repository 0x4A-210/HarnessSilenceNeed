# V3-81 — inih @ 2bbdec4a366c

- label: **negative** / silent / type `configuration` / introduced_by_this_change = None
- change: https://github.com/benhoyt/inih/commit/2bbdec4a366c8c39746ee0982e7ca0febbb044b6 (Expose INI_MAX_SECTION and INI_MAX_NAME in ini.h (#215))
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzzing/inihfuzz.c'] (target `inihfuzz`)

## 理由
本次提交把 ini.c 里写死的 MAX_SECTION/MAX_NAME（各 50）上移为 ini.h 中可被构建期覆盖的公开宏 INI_MAX_SECTION/INI_MAX_NAME（默认值不变），并在 meson_options.txt 里新增对应开关；ini_parse_stream 的栈缓冲区改为使用这两个宏作为大小。这是库侧的构建期配置项（宏/选项）变化，属于 configuration 语义。inih 的 oss-fuzz harness（fuzzing/inihfuzz.c）只通过公开的 ini_parse/ini_parse_string 接口喂入 INI 文本，不直接引用这些宏，也不依赖具体缓冲区大小：变更前后均可编译，固定语料回放无新崩溃，ini_parse_stream 中使用宏的行（ini.c:109,111）被语料执行到。harness 无需修改，属于本次提交引入的 implicit（silent）configuration 阴性。

## Rationale
This commit moves the hard-coded MAX_SECTION/MAX_NAME (50 each) out of ini.c into public, build-time overridable macros INI_MAX_SECTION/INI_MAX_NAME in ini.h (defaults unchanged) and adds matching meson options; ini_parse_stream's stack buffers now use these macros. This is a library-side build-configuration (macro/option) change, i.e. configuration semantics. inih's oss-fuzz harness (fuzzing/inihfuzz.c) only feeds INI text through the public ini_parse/ini_parse_string entry points; it neither references the macros nor depends on the buffer sizes: it builds before and after, fixed-corpus replay shows no new crash, and the lines in ini_parse_stream that use the macros (ini.c:109,111) are reached by the corpus. No harness change is needed: a silent configuration negative introduced by this commit.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 12,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 1.0,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 83971978,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 2,
    "execs": 83940630,
    "gap_covered": [
     2
    ]
   },
   {
    "seed": 3,
    "execs": 71144436,
    "gap_covered": [
     2
    ]
   }
  ]
 }
}
```
