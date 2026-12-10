# SN-03 — gpsd @ 1df61193e94b

- label: **positive** / explicit / type `input_format` / introduced_by_this_change = true
- gt_source: `historical_fix`（H 真实；归因为构造）
- M: `1df61193e94b8d09537272a256ce19eefffa4257`
- M^1: `6fded32d84b014afcd462beddce600e25362a031`
- H: `d76fb7d57925e4a8bed86c7176354a71de3c1831`
- harness rev: `228e432d2c6dd3d94ef6614435c5b62c42db52b5`
- source: `input/source/` = 745 files
- harness target: `FuzzJson`

## 退化原因

gpsd M（safe_atof 处理指数上溢/下溢）让 JSON 数字解析走新的指数路径；旧 FuzzJson 把非 NUL 结尾的 fuzzer 缓冲直接交给 libgps_json_unpack/json_toff_read，指数 token 在缓冲区末尾时越界读。H 用 calloc(Size+1)+memcpy 补 NUL 并前置 '{'。归因按构造样本处理：M 的新指数路径被旧 harness 越界触发。

## 证据

- M 1df61193 libgps/gpsutils.c: safe_atof() handles exponent overflow/underflow
- H d76fb7d57 FuzzJson.c: calloc(Size+1), memcpy, prepend 0x7b, pass DataFx
- H^1 FuzzJson.c passes (char *)Data directly to libgps_json_unpack/json_toff_read

## 链接

- M: https://gitlab.com/gpsd/gpsd/-/commit/1df61193e94b8d09537272a256ce19eefffa4257
- H: https://github.com/google/oss-fuzz/commit/d76fb7d57925e4a8bed86c7176354a71de3c1831
