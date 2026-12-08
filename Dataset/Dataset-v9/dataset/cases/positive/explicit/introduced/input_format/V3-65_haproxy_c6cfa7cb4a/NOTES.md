# V3-65 — haproxy @ c6cfa7cb4acc

- label: **positive** / explicit / type `input_format` / introduced_by_this_change = True
- change: https://github.com/HAProxy/haproxy/commit/c6cfa7cb4acc850b480d6e1fd6f3ec74cf690546 (MINOR: startup: rename readcfgfile in parse_cfg)
- origin: real_commit; route: historical_harness_fix; gt: oss_fuzz_fix
- harness: oss ['projects/haproxy/fuzz_cfg_parser.c'] (target `fuzz_cfg_parser`)
- fix H: https://github.com/google/oss-fuzz/commit/9fa746636837745f877706bc97e8878b9ad581e6

## 理由
本次提交(haproxy M c6cfa7cb4)把配置解析入口 readcfgfile(const struct cfgfile*) 重命名为 parse_cfg(...),同时配置输入模型从『文件路径 + fgets 读取』变为『内存中的 struct cfgfile{filename,content,size}』。这是本次 M 引入的输入格式/API 改变:OSS-Fuzz 的旧 fuzz_cfg_parser.c 仍以文件名调用 readcfgfile(filename),而该符号在 M 处已不存在,故 h(M^1) x lib(M) 链接失败;oss-fuzz 的修复 H(9fa746636)把 harness 改为用 fuzz 字节直接构造 cfgfile 并调用 parse_cfg,恢复构建。实测编译+链接矩阵:h(M^1)xlib(M^1)=ok、h(M^1)xlib(M)=fail(fuzz_cfg_parser 未产出)、h(fix)xlib(M)=ok。属于本次引入、由库改变配置输入格式/入口 API 导致旧 harness 无法链接的显式 input_format 阳性。

## Rationale
This commit (haproxy M c6cfa7cb4) renames the config-parsing entry readcfgfile(const struct cfgfile*) to parse_cfg(...), changing the config input model from 'a file path read with fgets' to 'an in-memory struct cfgfile{filename,content,size}'. This is an input-format/API change introduced by M: the old OSS-Fuzz fuzz_cfg_parser.c still calls readcfgfile(filename) by name, but that symbol no longer exists at M, so h(M^1) x lib(M) fails to link; the oss-fuzz fix H (9fa746636) rewrites the harness to build a struct cfgfile from the fuzz bytes and call parse_cfg, restoring the build. Measured compile+link matrix: h(M^1)xlib(M^1)=ok, h(M^1)xlib(M)=fail (fuzz_cfg_parser not produced), h(fix)xlib(M)=ok. An explicit input_format positive introduced by M, caused by the library changing the config input format/entry API so the old harness can no longer link.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "fail",
  "h(fix) x lib(M)": "ok"
 },
 "explicit_signal": "compile_failure"
}
```
