# SN-04 — uriparser @ 7e26c3e6c32e

- label: **positive** / explicit / type `api` / introduced_by_this_change = False
- M: `7e26c3e6c32eeffbf86eeac1922905befd2cfb2d`  (cmake: fix static lib name for MinGW)
- M^1: `b18432b36778145e13923042c7442b7d834973fb`
- H: `bdb0b339d045edd49846e7b691d85e84ff861337` (OSS-Fuzz harness fix)
- H^1: `c4075a9101dc76a4237b6f65025ca1b9fb8d1290` (old harness revision)
- source: `input/source/` = 65 files; `change.diff` = `git diff --full-index M^1 M`
- harness: `projects/uriparser/uri_dissect_query_malloc_fuzzer.cc`, `projects/uriparser/build.sh` (target `uri_dissect_query_malloc_fuzzer`)

## 理由
OSS-Fuzz 旧 uri_dissect_query_malloc_fuzzer.cc 先调用 uriDissectQueryMallocA 拆查询串，再调用 uriComposeQueryCharsRequiredA 求所需长度。若所需长度为 0，`std::vector<char> buf(0,0)` 为空，`&buf[0]` 是无效指针，随后 uriComposeQueryA 使用该指针导致空指针解引用。H（bdb0b339d，2020-07-22，标题 'Fix null dereference'）把 chars_required 初始化为 0，在 0 时释放 query_list 并返回，并改用 buf.data()。缺陷是 harness 对空缓冲区的处理错误，与库 M 无关，M^1 上同样存在，故 introduced=false。属于显式 api 退化。

## Rationale
The old OSS-Fuzz uri_dissect_query_malloc_fuzzer.cc dissects a query, asks uriComposeQueryCharsRequiredA() for the required size, then builds `std::vector<char> buf(chars_required, 0)` and takes `&buf[0]`. If chars_required is 0 the vector is empty and &buf[0] is invalid; uriComposeQueryA() is then called with that pointer. H (bdb0b339d, 2020-07-22, 'Fix null dereference') initializes chars_required to 0, returns early when it is 0 (freeing query_list), and uses buf.data(). Harness-side empty-buffer bug, independent of M and present at M^1, hence introduced=false. Explicit api degradation.

## 证据
- H^1: `int chars_required; std::vector<char> buf(chars_required, 0); char *dest = &buf[0];` with no zero check
- H bdb0b339d sets `int chars_required = 0;`, adds `if (!chars_required) { uriFreeQueryListA(query_list); return 0; }`, and replaces &buf[0] with buf.data()
- H commit title: 'Fix null dereference in uri_dissect_query_malloc_fuzzer'
- H diff is harness-only; the same pattern exists at M^1

