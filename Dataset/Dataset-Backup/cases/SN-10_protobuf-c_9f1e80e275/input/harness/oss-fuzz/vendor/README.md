# Vendored external harness sources (SN-10)

The original OSS-Fuzz Dockerfile cloned two guidovranken repositories without
pinning. Both original URLs now return 404. To satisfy "harness is complete",
pinned mirror snapshots are vendored here (see `VENDOR.json`):

- `vendor/protobuf-c-fuzzers` → build layout `$SRC/protobuf-c-fuzzers`
- `vendor/fuzzing-headers` → build layout `$SRC/fuzzing-headers`

`build.sh` still expects those paths. For an offline build, copy or symlink:

```sh
cp -r vendor/fuzzing-headers "$SRC/fuzzing-headers"
cp -r vendor/protobuf-c-fuzzers "$SRC/protobuf-c-fuzzers"
```

The protobuf-c library itself comes from `input/source/` (M tree).
