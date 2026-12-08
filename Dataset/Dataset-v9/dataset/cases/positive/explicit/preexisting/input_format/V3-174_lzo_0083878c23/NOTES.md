# V3-174 — lzo @ 0083878c235a

- label: **positive** / explicit / type `input_format` / introduced_by_this_change = False
- M: `0083878c235a89ef96a009d1ff0b500f3a364e4b`  (Release 2.10)
- M^1: `3d579ac72b51133740d8dcbe9c763ec12444f02c`
- H: `9503ea34f5c8b3374f621906768ffadf7d345876` (OSS-Fuzz harness fix)
- H^1: `11d320067bc6c69d2fd2ea930b5eaa3574bc158b` (old harness revision)
- source: `input/source/` = 306 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/lzo/lzo_compress_target.c`, `projects/lzo/build.sh` (target `lzo_compress_target`)

## 理由
OSS-Fuzz 旧 lzo_compress_target.c 直接用输入长度 `size` 声明两个栈上变长数组，输入超过线程栈容量（常见 8 MiB，两数组约 size+size/16 字节，>1MiB 即可触发）时栈溢出崩溃。H（9503ea34f，2023-03-01，'fix crash on large inputs'）在入口把 size 截到 1<<20。缺陷是 harness 对输入尺寸没有上限，与库版本无关，M^1 上同样存在，故 introduced=false。属于显式 input_format（输入尺寸/格式约束）退化。

## Rationale
The old OSS-Fuzz lzo_compress_target.c sizes two stack VLAs directly from the fuzz input; an input larger than the stack (about 1 MiB is enough for both arrays) overflows the stack and crashes. H (9503ea34f, 2023-03-01, 'fix crash on large inputs') clamps size to 1<<20. The defect is harness-side input-size handling, independent of the library version, and exists at M^1 too, hence introduced=false. Explicit input_format degradation.

## 证据
- H^1 lines 44-45: `unsigned char in[size > 0 ? size : 1];` and `out[size + size/16 + 64 + 3]`
- H 9503ea34f adds `if (size > (1 << 20)) size = 1 << 20;` before the arrays
- H diff is harness-only; the same VLAs exist at M^1

