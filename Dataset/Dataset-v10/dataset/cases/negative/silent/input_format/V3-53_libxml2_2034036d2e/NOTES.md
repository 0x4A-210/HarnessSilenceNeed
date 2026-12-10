# V3-53 — libxml2 @ 2034036d2e8d

- label: **negative** / silent / type `input_format` / introduced_by_this_change = None
- change: https://github.com/GNOME/libxml2/commit/2034036d2e8d5f1eac8302aa477ff563aa4670c6 (xmlstring: Reject lead bytes from 0xF8 in xmlGetUTF8Char)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['fuzz/xml.c'] (target `xml`)

## 理由
本次提交在 xmlGetUTF8Char() 解码 4 字节 UTF-8 序列的分支里补了一条检查：当首字节 c >= 0xF8 时直接跳到错误处理。按 RFC 3629，0xF8 起的首字节本不合法（会开启 5 字节以上序列），但旧代码用 0x7 掩码会把它们误读成 0xF0–0xF7，使 F8 90 80 80 被当成 U+10000 解码。xmlGetUTF8Char 是 XML 解析中逐字符都会走的底层函数，xml harness 解析任意字节流时必经。这看上去像『库改了输入字节序列的解析/校验方式、直接喂字节的 harness 可能失配』的 input_format 退化。但改动只是把本就非法的输入更早判为错误，错误返回约定不变；xml harness 只把字节交给 libxml2 解析并消费其错误码，不依赖对非法 UTF-8 的旧解读；变更前后均可编译，固定语料回放无新崩溃，新增的 0xF8 检查被语料执行到。harness 无需修改，属于显式 input_format 阴性。

## Rationale
This commit adds a check to the 4-byte branch of xmlGetUTF8Char(): when the lead byte c >= 0xF8 it goes straight to error handling. Per RFC 3629 lead bytes from 0xF8 are not valid UTF-8 (they would begin a five-or-more-byte sequence), but the old code masked with 0x7 and so read them as 0xF0-0xF7, decoding F8 90 80 80 as U+10000. xmlGetUTF8Char is the low-level routine every character of XML parsing goes through, which the xml harness always exercises. On the surface this looks like an input_format degradation where the library changed how the input byte sequence is parsed/validated and a harness feeding bytes might mismatch. But the change only rejects already-invalid input earlier and the error-return contract is unchanged; the xml harness only hands bytes to libxml2 and consumes its error codes, not depending on the old reading of invalid UTF-8; it builds before and after, fixed-corpus replay shows no new crash, and the new 0xF8 check is executed by the corpus. No harness change is needed: an explicit input_format negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 366,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 0.5,
 "fuzz_M": {
  "without_fix": [
   {
    "seed": 1,
    "execs": 537836,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 2,
    "execs": 455870,
    "gap_covered": [
     1
    ]
   },
   {
    "seed": 3,
    "execs": 619404,
    "gap_covered": [
     1
    ]
   }
  ]
 }
}
```
