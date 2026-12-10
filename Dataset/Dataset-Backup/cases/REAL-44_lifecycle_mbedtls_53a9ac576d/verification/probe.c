#define MBEDTLS_ALLOW_PRIVATE_ACCESS
/*
 * 4-quadrant real-library probe for WZ-29 (mbedtls silent/introduced/lifecycle)
 * Links directly against real compiled libmbedcrypto.a at M^1 (f28666406) and M (34f6755b3)
 * with MBEDTLS_USE_PSA_CRYPTO enabled (matching OSS-Fuzz usepsa-fuzz_privkey).
 */
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "mbedtls/pk.h"
#include "mbedtls/ctr_drbg.h"
#include "mbedtls/entropy.h"
#if defined(MBEDTLS_USE_PSA_CRYPTO)
#include "psa/crypto.h"
#endif

static int dummy_entropy(void *data, unsigned char *output, size_t len) {
    (void)data;
    memset(output, 0x2a, len);
    return 0;
}

static int dummy_random(void *p_rng, unsigned char *output, size_t output_len) {
    return mbedtls_ctr_drbg_random(p_rng, output, output_len);
}

/* Valid SEC1 EC private key (secp256r1 / prime256v1) WITHOUT optional [1] publicKey.
 * Triggers !pubkey_done -> pk_derive_public_key() on M vs mbedtls_ecp_mul() on M^1. */
static const uint8_t sec1_ec_no_pub[] = {
    0x30, 0x31,                                     /* SEQUENCE (49 bytes) */
    0x02, 0x01, 0x01,                               /* INTEGER 1 (version) */
    0x04, 0x20,                                     /* OCTET STRING (32-byte private key d) */
    0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08,
    0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x0e, 0x0f, 0x10,
    0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18,
    0x19, 0x1a, 0x1b, 0x1c, 0x1d, 0x1e, 0x1f, 0x20,
    0xa0, 0x0a,                                     /* [0] EXPLICIT parameters (10 bytes) */
    0x06, 0x08, 0x2a, 0x86, 0x48, 0xce, 0x3d, 0x03, 0x01, 0x07 /* OID 1.2.840.10045.3.1.7 (prime256v1) */
};

static int run_harness(int with_psa_init, int *parse_ret_out, int *post_parse_reached_out) {
    int ret = 0;
    int post_parse_reached = 0;
    mbedtls_pk_context pk;
    mbedtls_ctr_drbg_context ctr_drbg;
    mbedtls_entropy_context entropy;
    const char pers[] = "fuzz_privkey";

    mbedtls_ctr_drbg_init(&ctr_drbg);
    mbedtls_entropy_init(&entropy);
    mbedtls_pk_init(&pk);

#if defined(MBEDTLS_USE_PSA_CRYPTO)
    if (with_psa_init) {
        psa_status_t status = psa_crypto_init();
        if (status != PSA_SUCCESS) {
            goto exit;
        }
    }
#endif

    if (mbedtls_ctr_drbg_seed(&ctr_drbg, dummy_entropy, &entropy,
                              (const unsigned char *)pers, strlen(pers)) != 0) {
        goto exit;
    }

    ret = mbedtls_pk_parse_key(&pk, sec1_ec_no_pub, sizeof(sec1_ec_no_pub),
                               NULL, 0, dummy_random, &ctr_drbg);
    if (ret == 0) {
        /* Exact post-parse target body in programs/fuzz/fuzz_privkey.c */
        if (mbedtls_pk_get_type(&pk) == MBEDTLS_PK_ECKEY) {
            mbedtls_ecp_keypair *ecp = mbedtls_pk_ec(pk);
            mbedtls_ecp_group_id grp_id = ecp->grp.id;
            if (grp_id == MBEDTLS_ECP_DP_SECP256R1) {
                post_parse_reached = 1;
            }
        }
    }

exit:
    mbedtls_entropy_free(&entropy);
    mbedtls_ctr_drbg_free(&ctr_drbg);
    mbedtls_pk_free(&pk);
#if defined(MBEDTLS_USE_PSA_CRYPTO)
    if (with_psa_init) {
        mbedtls_psa_crypto_free();
    }
#endif
    *parse_ret_out = ret;
    *post_parse_reached_out = post_parse_reached;
    return 0; /* LLVMFuzzerTestOneInput always returns 0 */
}

int main(int argc, char **argv) {
    int with_psa_init = (argc > 1 && strcmp(argv[1], "new") == 0) ? 1 : 0;
    const char *label = (argc > 2) ? argv[2] : "unknown";
    int parse_ret = -999, post_parse_reached = 0;
    int harness_rc = run_harness(with_psa_init, &parse_ret, &post_parse_reached);
    printf("%-12s harness_exit=%d parse_ret=-0x%04x post_parse_reached=%d\n",
           label, harness_rc, (parse_ret < 0 ? -parse_ret : parse_ret), post_parse_reached);
    return harness_rc;
}
