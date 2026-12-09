#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <openssl/pem.h>
#include <openssl/x509.h>
#include <openssl/x509v3.h>

#define CURLE_OK 0
#define CURLE_PEER_FAILED_VERIFICATION 60

/* Faithful extract of lib/vtls/openssl.c ossl_verifyhost() at M^1 (71eead33) vs M (575afad2) */
static int ossl_verifyhost_sim(X509 *server_cert, const char *hostname) {
    size_t hostlen = strlen(hostname);
    int result = CURLE_OK;
    bool matched = false;
#ifdef VERSION_M_PARENT
    bool dNSName = false;
#endif

    STACK_OF(GENERAL_NAME) *altnames =
        (STACK_OF(GENERAL_NAME) *)X509_get_ext_d2i(server_cert, NID_subject_alt_name, NULL, NULL);
    if (altnames) {
        int numalts = sk_GENERAL_NAME_num(altnames);
        for (int i = 0; i < numalts && !matched; i++) {
            const GENERAL_NAME *check = sk_GENERAL_NAME_value(altnames, i);
            if (check->type == GEN_DNS) {
#ifdef VERSION_M_PARENT
                dNSName = true;
#endif
                const char *altptr = (const char *)ASN1_STRING_get0_data(check->d.dNSName);
                size_t altlen = (size_t)ASN1_STRING_length(check->d.dNSName);
                if (altlen == hostlen && memcmp(altptr, hostname, hostlen) == 0) {
                    matched = true;
                }
            }
        }
        GENERAL_NAMES_free(altnames);
    }

    if (matched) {
        result = CURLE_OK;
    }
#ifdef VERSION_M_PARENT
    else if (dNSName) {
        result = CURLE_PEER_FAILED_VERIFICATION;
    } else {
        /* M^1 Common Name fallback (removed in M 575afad2976e7ac7dc9bcee6a23d763477e92486) */
        int i = -1, j;
        const X509_NAME *name = X509_get_subject_name(server_cert);
        if (name) {
            while ((j = X509_NAME_get_index_by_NID(name, NID_commonName, i)) >= 0)
                i = j;
        }
        if (i >= 0) {
            const ASN1_STRING *tmp = X509_NAME_ENTRY_get_data(X509_NAME_get_entry(name, i));
            const char *cn = (const char *)ASN1_STRING_get0_data(tmp);
            size_t cnlen = (size_t)ASN1_STRING_length(tmp);
            if (cn && cnlen == hostlen && memcmp(cn, hostname, hostlen) == 0) {
                result = CURLE_OK;
            } else {
                result = CURLE_PEER_FAILED_VERIFICATION;
            }
        } else {
            result = CURLE_PEER_FAILED_VERIFICATION;
        }
    }
#else
    else {
        /* M (575afad2): no Common Name fallback (RFC 9525) */
        result = CURLE_PEER_FAILED_VERIFICATION;
    }
#endif
    return result;
}

int main(int argc, char **argv) {
    FILE *fp = fopen(argv[1], "r");
    if (!fp) return 2;
    X509 *cert = PEM_read_X509(fp, NULL, NULL, NULL);
    fclose(fp);
    if (!cert) return 3;

    int rc = ossl_verifyhost_sim(cert, "tls.test");
    int post_handshake_reached = (rc == CURLE_OK) ? 1 : 0;
    printf("verify_rc=%d post_handshake_reached=%d harness_exit=0\n", rc, post_handshake_reached);
    X509_free(cert);
    return 0; /* Silent: harness never crashes even when verification fails */
}
