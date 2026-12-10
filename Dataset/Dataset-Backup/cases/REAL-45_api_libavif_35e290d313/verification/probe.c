/*
 * 4-quadrant real-library probe for WZ-30 (libavif silent/introduced/api)
 * Links directly against real compiled libavif.a at M^1 (31ca095d9) and M (35e290d31).
 * Exercises the exact avifDecoderParse() path used by ParseAvifTest.Parse and
 * DecodeAvifTest.Decode in tests/gtest/avif_fuzztest_dec.cc via
 * ArbitraryAvifDecoderPossiblyNoContent() in tests/gtest/avif_fuzztest_helpers.h,
 * feeding the upstream 16-bit Sample Transform AVIF test image weld_sato_12B_8B_q0.avif.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include "avif/avif.h"

static uint8_t *read_file(const char *path, size_t *out_len) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (sz <= 0) { fclose(f); return NULL; }
    uint8_t *buf = (uint8_t *)malloc((size_t)sz);
    if (!buf) { fclose(f); return NULL; }
    if (fread(buf, 1, (size_t)sz, f) != (size_t)sz) {
        free(buf);
        fclose(f);
        return NULL;
    }
    fclose(f);
    *out_len = (size_t)sz;
    return buf;
}

int main(int argc, char **argv) {
    int use_new_flags = (argc > 1 && strcmp(argv[1], "new") == 0) ? 1 : 0;
    const char *label = (argc > 2) ? argv[2] : "unknown";
    const char *avif_path = (argc > 3) ? argv[3] : "probe_wz30/m_curr/tests/data/weld_sato_12B_8B_q0.avif";

    size_t len = 0;
    uint8_t *data = read_file(avif_path, &len);
    if (!data) {
        fprintf(stderr, "Failed to read %s\n", avif_path);
        return 2;
    }

    avifDecoder *decoder = avifDecoderCreate();
    if (!decoder) {
        free(data);
        return 3;
    }

    /* Old ArbitraryAvifDecoderPossiblyNoContent() can at most set COLOR_AND_ALPHA | GAIN_MAP.
     * Fixed version also includes AVIF_IMAGE_CONTENT_SAMPLE_TRANSFORMS (1 << 3). */
    avifImageContentTypeFlags flags = AVIF_IMAGE_CONTENT_COLOR_AND_ALPHA | AVIF_IMAGE_CONTENT_GAIN_MAP;
    if (use_new_flags) {
#ifdef AVIF_IMAGE_CONTENT_SAMPLE_TRANSFORMS
        flags |= AVIF_IMAGE_CONTENT_SAMPLE_TRANSFORMS;
#else
        flags |= (1u << 3);
#endif
    }
    decoder->imageContentToDecode = flags;

    avifResult res = avifDecoderSetIOMemory(decoder, data, len);
    if (res == AVIF_RESULT_OK) {
        res = avifDecoderParse(decoder);
    }

    /* For weld_sato_12B_8B_q0.avif:
     * - When Sample Transform decoding is active, decoder->image->depth is 16 (sato output).
     * - When Sample Transform decoding is silently skipped, decoder->image->depth is 12 (base layer only). */
    unsigned int depth = decoder->image ? decoder->image->depth : 0;
    int sato_reached = (res == AVIF_RESULT_OK && depth == 16) ? 1 : 0;

    printf("%-12s harness_exit=0 parse_res=%d (%s) depth=%u sato_reached=%d\n",
           label, (int)res, avifResultToString(res), depth, sato_reached);

    avifDecoderDestroy(decoder);
    free(data);
    return 0;
}
