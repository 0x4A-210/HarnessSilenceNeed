/* WZ-21 probe
 *
 * 目的：区分 libopus 定点构建的两种编译期配置
 *   - res24 开（M 之后的默认）：opus_res 是 32 位，16 位零点专用路径不编译
 *   - res24 关（M 之前的行为 / 参考修复后的 oss-fuzz `fixed` 变体）：opus_res 是 16 位
 *
 * 同一份 probe 链接两种 libopus.a，逐条断言目标路径是否可达。
 */
#include <stdio.h>
#include <string.h>
#include <stdint.h>

/* 直接吃被链接的那份 libopus 的 config.h：
 * 这样 ENABLE_RES24 / FIXED_POINT 与库本身严格一致，不靠命令行猜。 */
#include "config.h"

#include "opus.h"
#include "celt/arch.h"

static uint32_t
fnv1a(const unsigned char *p, int n)
{
    uint32_t h = 2166136261u;
    int i;
    for (i = 0; i < n; i++) {
        h ^= p[i];
        h *= 16777619u;
    }
    return h;
}

int
main(void)
{
    OpusEncoder *enc;
    opus_int16 pcm[960];
    unsigned char out[1500];
    uint32_t h[3];
    int err = 0;
    int f, i, n;

    printf("MAX_ENCODING_DEPTH=%d\n", (int)MAX_ENCODING_DEPTH);
    printf("sizeof_opus_res=%d\n", (int)sizeof(opus_res));
    printf("RES_SHIFT=%d\n", (int)RES_SHIFT);

    enc = opus_encoder_create(48000, 1, OPUS_APPLICATION_AUDIO, &err);
    if (err != OPUS_OK || enc == NULL) {
        printf("create_failed=%d\n", err);
        return 1;
    }
    opus_encoder_ctl(enc, OPUS_SET_BITRATE(64000));
    opus_encoder_ctl(enc, OPUS_SET_COMPLEXITY(10));
    opus_encoder_ctl(enc, OPUS_SET_VBR(1));

    /* 满幅方波：每 5 个采样翻转一次，逼 dc_reject 走到饱和/不饱和的分叉 */
    for (i = 0; i < 960; i++)
        pcm[i] = ((i / 5) % 2) ? 32767 : -32768;

    for (f = 0; f < 3; f++) {
        n = opus_encode(enc, pcm, 960, out, (opus_int32)sizeof(out));
        if (n < 0) {
            printf("frame%d_error=%d\n", f, n);
            h[f] = 0;
            continue;
        }
        h[f] = fnv1a(out, n);
        printf("frame%d_len=%d frame%d_fnv=%08x\n", f, n, f, h[f]);
    }

    printf("stream_fnv=%08x\n", h[0] ^ (h[1] * 3u) ^ (h[2] * 7u));
    opus_encoder_destroy(enc);
    return 0;
}
