# V3-52 — brotli @ ff2b03fcdc18

- label: **negative** / explicit / type `lifecycle` / introduced_by_this_change = None
- change: https://github.com/google/brotli/commit/ff2b03fcdc183b3e2fdb4c633f4608d04913b26a (Merge pull request #1539 from lenamonj:static-init-lazy)
- origin: real_commit; route: forward_scan; gt: experiment
- harness: intree ['c/fuzz/decode_fuzzer.c'] (target `decode_fuzzer`)

## 理由
本次提交把 brotli 解码器的静态查找表初始化改为惰性：BrotliDecoderStateInit() 在初始化解码器状态之前先调用 BrotliDecoderEnsureStaticInit()，仅在首次使用时构建共享的静态表，失败则返回 BROTLI_FALSE。这是解码器对象初始化生命周期上新增的一步，而 decode_fuzzer 每次解码都要先 BrotliDecoderStateInit，故必经此路径。初始化契约不变（成功仍返回 TRUE，分配与失败路径语义一致），表面上像是『库在被调用的解码器初始化里加了新的前置步骤、harness 可能需要配合调用』的 lifecycle 退化。但 decode_fuzzer 只按既有方式创建解码器、喂入数据、读取输出，BrotliDecoderEnsureStaticInit 对调用者完全透明；变更前后均可编译，固定语料回放无新崩溃，新增的 EnsureStaticInit 调用在多个输入上被执行到。harness 无需修改，属于显式 lifecycle 阴性。

## Rationale
This commit makes brotli's decoder static lookup-table initialization lazy: BrotliDecoderStateInit() now calls BrotliDecoderEnsureStaticInit() before initializing the decoder state, building the shared static tables only on first use and returning BROTLI_FALSE on failure. This is a new step in the decoder object's initialization lifecycle, and decode_fuzzer runs BrotliDecoderStateInit on every decode, so the path is always taken. The initialization contract is unchanged (success still returns TRUE, and the allocation/failure paths keep their semantics), so on the surface it looks like a lifecycle degradation where the library added a new prerequisite step inside a called decoder initializer and a harness might need to cooperate. But decode_fuzzer only creates the decoder the usual way, feeds data and reads output, and BrotliDecoderEnsureStaticInit is entirely transparent to the caller; it builds before and after, fixed-corpus replay shows no new crash, and the new EnsureStaticInit call is executed on several inputs. No harness change is needed: an explicit lifecycle negative.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "ok",
  "h(M^1) x lib(M)": "ok"
 },
 "replay": {
  "corpus_size": 59,
  "crashes_lib_parent": 0,
  "crashes_lib_M": 0
 },
 "patch_cov": 0.5
}
```
