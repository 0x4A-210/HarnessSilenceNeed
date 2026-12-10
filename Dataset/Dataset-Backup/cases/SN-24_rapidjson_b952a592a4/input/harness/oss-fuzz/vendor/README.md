# Vendored external harness sources (SN-24)

The original OSS-Fuzz Dockerfile cloned `guidovranken/rapidjson-fuzzers`
without pinning; that URL now returns 404. A pinned mirror snapshot is
vendored here (see `VENDOR.json`):

- `vendor/rapidjson-fuzzers/fuzzer.cpp`
- `vendor/rapidjson-fuzzers/fuzzer_seed_corpus.zip`

`build.sh` runs from the `rapidjson-fuzzers` workdir and expects these two
files. For an offline build, copy them there:

```sh
cp vendor/rapidjson-fuzzers/fuzzer.cpp .
cp vendor/rapidjson-fuzzers/fuzzer_seed_corpus.zip .
```

The rapidjson library itself comes from `input/source/` (M tree).
