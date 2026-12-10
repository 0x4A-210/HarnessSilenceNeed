/* SPDX-License-Identifier: LGPL-2.1-or-later OR (GPL-2.0-or-later WITH eCos-exception-2.0) */
/*
  This file is part of GNU libmicrohttpd.
  Copyright (C) 2026 Evgeny Grin (Karlson2k)

  GNU libmicrohttpd is free software; you can redistribute it and/or
  modify it under the terms of the GNU Lesser General Public
  License as published by the Free Software Foundation; either
  version 2.1 of the License, or (at your option) any later version.

  GNU libmicrohttpd is distributed in the hope that it will be useful,
  but WITHOUT ANY WARRANTY; without even the implied warranty of
  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
  Lesser General Public License for more details.

  Alternatively, you can redistribute GNU libmicrohttpd and/or
  modify it under the terms of the GNU General Public License as
  published by the Free Software Foundation; either version 2 of
  the License, or (at your option) any later version, together
  with the eCos exception, as follows:

    As a special exception, if other files instantiate templates or
    use macros or inline functions from this file, or you compile this
    file and link it with other works to produce a work based on this
    file, this file does not by itself cause the resulting work to be
    covered by the GNU General Public License. However the source code
    for this file must still be made available in accordance with
    section (3) of the GNU General Public License v2.

    This exception does not invalidate any other reasons why a work
    based on this file might be covered by the GNU General Public
    License.

  You should have received copies of the GNU Lesser General Public
  License and the GNU General Public License along with this library;
  if not, see <https://www.gnu.org/licenses/>.
*/

/**
 * @file src/tests/acme/acme_test_certs.h
 * @brief  Certificates and keys for the ACME TLS-ALPN-01 challenge tests
 * @author Karlson2k (Evgeny Grin)
 *
 * All certificates are self-signed, valid for one hundred years and share
 * the same subject prefix "C=CH, ST=Geneva, L=Geneva, O=test-libmicrohttpd".
 *
 * The "server" certificate is the reply for any non-ACME connection.
 * The two "challenge" certificates are the replies for the ACME TLS-ALPN-01
 * challenge on two different domains.  Challenge certificate "B" repeats
 * the common name of the "server" certificate and uses a completely
 * different type of the key, so that the served certificate cannot be
 * identified by the name or by the key type alone.
 *
 * The challenge certificates are formed as required by RFC 8737, section 3:
 * the subjectAltName extension has a single dNSName entry and the critical
 * acmeIdentifier extension (OID 1.3.6.1.5.5.7.1.31) holds the DER encoded
 * OCTET STRING with the SHA-256 digest of the key authorization.  The key
 * authorization is the challenge token joined by a dot with the account
 * thumbprint "nRbYuckWQyMDAm6D2H4p7ZiK9yT6R8UUD0vZNWqv8ps" (synthetic).
 * The tokens are the examples from RFC 8555:
 * "LoqXcYV8q5ONbJQxbmR7SCTNo3tiAXDfowyjxAjEuX0" for "A" and
 * "DGyRejmCefe7v4NfDGDKfA" for "B".
 */

#ifndef MHD_ACME_TEST_CERTS_H
#define MHD_ACME_TEST_CERTS_H 1

/**
 * The domain validated by the challenge certificate "A"
 */
#define mhdt_ACME_CHLNG_A_DOMAIN "acme-test1.example"

/**
 * The domain validated by the challenge certificate "B"
 */
#define mhdt_ACME_CHLNG_B_DOMAIN "acme-test2.example"


/* *INDENT-OFF* */
/**
 * The certificate for all non-ACME connections.
 * RSA 4096, CN=test-mhd-server, SAN: DNS:localhost, IP:127.0.0.1, IP:[::1]
 */
#define mhdt_ACME_SRV_CERT_PEM                                               \
        "-----BEGIN CERTIFICATE-----\n"                                      \
        "MIIGATCCA+mgAwIBAgIUZ9L0ZZRAMrVCCQFFzX/Xp5LwJJ8wDQYJKoZIhvcNAQEL\n" \
        "BQAwZjELMAkGA1UEBhMCQ0gxDzANBgNVBAgMBkdlbmV2YTEPMA0GA1UEBwwGR2Vu\n" \
        "ZXZhMRswGQYDVQQKDBJ0ZXN0LWxpYm1pY3JvaHR0cGQxGDAWBgNVBAMMD3Rlc3Qt\n" \
        "bWhkLXNlcnZlcjAgFw0yNjA4MzExNDM3MjBaGA8yMTI2MDkwMTE0MzcyMFowZjEL\n" \
        "MAkGA1UEBhMCQ0gxDzANBgNVBAgMBkdlbmV2YTEPMA0GA1UEBwwGR2VuZXZhMRsw\n" \
        "GQYDVQQKDBJ0ZXN0LWxpYm1pY3JvaHR0cGQxGDAWBgNVBAMMD3Rlc3QtbWhkLXNl\n" \
        "cnZlcjCCAiIwDQYJKoZIhvcNAQEBBQADggIPADCCAgoCggIBANNdODgKFQX1QYKO\n" \
        "iH8J1j/iUXds+qXpm5LKOW1lPsYOTPEUj9DmzBmjjJa6OE+5W3W7BHWEfNF7AOJb\n" \
        "ZN9WyOtdcJh4ctBdxHi0IVGkDME2Q7HSF8GS7chXLolGUZ2/vZvgZXDYa1pPH3v2\n" \
        "pmFS8g/D8puRpV6yuPaIF5N2yK653hDll7wJQtsOIllWa9pS93MkdOvhezzxOpOh\n" \
        "hRlG+UMuizlAvZDBaF/ScztLoykiz5YbC4oqe8Yc71+q2uLcjab//Tg7bBLIszrn\n" \
        "ftXqWNzCz/NuO7g3//E2KAn/CQ+AOUXrr31yn9WjL2VVnIlsoSPOQzHg4uAJCQiU\n" \
        "PDb429E6p2r8GF/EIsa9i4Si0xBeaS5q1p0zCPUFwn5OQp+2LbkjkYarxz9/1xO7\n" \
        "uNj/MuEGnz+ikbD1G38NopFheVZPhSNMt5w9pEMbOMwGa0HzCqodt3P3QRbRXJyt\n" \
        "Lvc9bnRRtmCoH5deZGey2e0bMD/hO3D+Mgwm0X0eYUTi8yHIzNGcOLuNcE1a1apT\n" \
        "rRfoPzaBetbsihcbolRbuVVezeapU75ttjH9xozfXQhU1IyoNn4ZwaefOCOoaIY5\n" \
        "FqPc7AbaUQnUGPgfc+FGABzvHqpZ060zJjOKMkdBkNaovIXZdLcrObtbxFZO93gq\n" \
        "o5sVgOxQpgtsZQumORH4KEogHvjdAgMBAAGjgaQwgaEwHwYDVR0jBBgwFoAULOqQ\n" \
        "ne2Tsakom6X4bKgDgb1gDeQwDAYDVR0TAQH/BAIwADAOBgNVHQ8BAf8EBAMCBaAw\n" \
        "EwYDVR0lBAwwCgYIKwYBBQUHAwEwLAYDVR0RBCUwI4IJbG9jYWxob3N0hwR/AAAB\n" \
        "hxAAAAAAAAAAAAAAAAAAAAABMB0GA1UdDgQWBBQs6pCd7ZOxqSibpfhsqAOBvWAN\n" \
        "5DANBgkqhkiG9w0BAQsFAAOCAgEAsLeSrXQC6qkXADn+KmW8F5CgNdQ1hpzHBXZv\n" \
        "Y8cWq9t6sHF33H2YRYZSRLmREjxiXe+/+988AzaQ60ALpl2YkvJ8OVGvU3Ou5Ya+\n" \
        "WKMm9ieXaTv+TvfFo/Kb0b0SnPcQ1aJoxeQxwIb09BZDapqxMHLo8ZOtoPUZ441m\n" \
        "5qQWGVXQ9wyLL+EsaeAOet9GrmNuRnkvIHfmc5rR23uzZwoz/FLoQqM0CXQ4STrA\n" \
        "PRu0DMEqafNp5VU391UegYFMXspQiUUbDngHzw1cxF0EP3WHzT81ZBcVdTM2Be+x\n" \
        "HAE9XfjQ7klquspNXK37S/zh15L2iXaMP2oRtzPcNkCCsQFkvkNvVOJlv/kTI755\n" \
        "Rs29BcTFT0L7ylN7JaS4euMUjTRkChTeYfSNlAqreKUuSGLqNxOYufK7ZZP/+8OY\n" \
        "/LUs9LHKSCyjjXPb/CKjPkK/b9WiusX3+30+lLe7JgG4aeOInm53ZuIggx8LK4iE\n" \
        "6B17zIlG1cZmvnFh0lsZR63+QtvwwQ+nAC4Q3EupB40MQJR1i3CZwGsHhiwajteW\n" \
        "SVKMtx9pPQv/iXfLCH5Boy2rH4Xv2sD3NM4WuzQlwIxJJKcBtlPxvaeiQlemrABf\n" \
        "FL1lu601jcVdGZTtYRdLVfPh6w5ID1zDzjKHkg4/9FSgqxurC7mdxubsfbMSQtLk\n" \
        "5tKZN+0=\n"                                                         \
        "-----END CERTIFICATE-----\n"

/**
 * The private key for #mhdt_ACME_SRV_CERT_PEM
 */
#define mhdt_ACME_SRV_KEY_PEM                                                \
        "-----BEGIN PRIVATE KEY-----\n"                                      \
        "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\n" \
        "EJ+F6dRWHnvqXcwIWHjHPPwcsaad4A65\n"                                 \
        "-----END PRIVATE KEY-----\n"

/**
 * The ACME challenge certificate for #mhdt_ACME_CHLNG_A_DOMAIN.
 * RSA 4096, CN=test-acme-challenge
 */
#define mhdt_ACME_CHLNG_A_CERT_PEM                                           \
        "-----BEGIN CERTIFICATE-----\n"                                      \
        "MIIGGDCCBACgAwIBAgIUWdg2aI2BGpzJpHF3q/3WC3L3p3EwDQYJKoZIhvcNAQEL\n" \
        "BQAwajELMAkGA1UEBhMCQ0gxDzANBgNVBAgMBkdlbmV2YTEPMA0GA1UEBwwGR2Vu\n" \
        "ZXZhMRswGQYDVQQKDBJ0ZXN0LWxpYm1pY3JvaHR0cGQxHDAaBgNVBAMME3Rlc3Qt\n" \
        "YWNtZS1jaGFsbGVuZ2UwIBcNMjYwODMxMTQzNzIwWhgPMjEyNjA5MDExNDM3MjBa\n" \
        "MGoxCzAJBgNVBAYTAkNIMQ8wDQYDVQQIDAZHZW5ldmExDzANBgNVBAcMBkdlbmV2\n" \
        "YTEbMBkGA1UECgwSdGVzdC1saWJtaWNyb2h0dHBkMRwwGgYDVQQDDBN0ZXN0LWFj\n" \
        "bWUtY2hhbGxlbmdlMIICIjANBgkqhkiG9w0BAQEFAAOCAg8AMIICCgKCAgEA+wAF\n" \
        "ZGAP0bAc3a6V5BCbddleMgPl7XnCaw8LAvzsnXlReO5gasEV0J4qBkx2b7P8qiJE\n" \
        "zW/AIAmxat2HlViWPQDcR+lgM9+dCYtlrAE+6/wE8FdSmP5poe0CjqlaC72/1Jbr\n" \
        "WzkXdC87NbGZEQatGc1Dm59J0T8L60NLSpmEA4MnyxQcyA5bMgDBMkuE2IpIiiY5\n" \
        "CaSMDvwj0v1o2YjVFni9gpjW557YMJtf5nc3ZHceEHGjF6j5YusBvtqhJ1l9DUN1\n" \
        "eC3xCMEjuWJP9/z8T6+4oG1mn9cx9rcd/hVvM16BFBZYNj5lAW6D06pLo/NwEbBw\n" \
        "mlyF5i7tHZejPg7djPjOqely6tlhooMMpSnSZ5Md/v5iIXgNUrM1Rw6fPrIy5Ioo\n" \
        "GBZ6F+WUb/KsdABy6wXhZIRxb8xXPy3OjI3GRJFHkuZrv7JkV5BrtCx4IbqtaBem\n" \
        "b6PntExzvtZwnHCm/i+mrpf9COtJwlZI5WXOzZ582OivrA1G9HFdsPH9vYTyzpWH\n" \
        "9F9Vo7pSKm/pJ6e5Rfxff2zktxwL3nsN3oGhSyelqVnQBSXvOxABMEPVxbbgaKA0\n" \
        "7eNeHBXwzajeBl1M4gLQlVEDC9li3IpbEfBdzZieSJaNbnd06Jnk+Et7wm646GCV\n" \
        "DJ2U3Mss2iU18vipCE0JUaT2ecs9gvt9e05X5BcCAwEAAaOBszCBsDAfBgNVHSME\n" \
        "GDAWgBTpYKJHLroAze4Ii3deRWoldmMm+jAMBgNVHRMBAf8EAjAAMA4GA1UdDwEB\n" \
        "/wQEAwIHgDAdBgNVHREEFjAUghJhY21lLXRlc3QxLmV4YW1wbGUwHQYDVR0OBBYE\n" \
        "FOlgokcuugDN7giLd15FaiV2Yyb6MDEGCCsGAQUFBwEfAQH/BCIEIPLGBRPQeB8f\n" \
        "rpo0yvkswvcjBZOCCa4cGnjVp1qMp575MA0GCSqGSIb3DQEBCwUAA4ICAQDkHv8I\n" \
        "ra7wwYEg/wpjDyZnBAZvZslGyiX1rd58Gwp77htjx6C8ccjwEh05BOwgRFhYDvAs\n" \
        "Jpi0TXDMN4VI1353UplQQgBWaPbnXuBs8ppPMDRnH5TB+HAvEUJo/xMCwsjzHiub\n" \
        "Q3uU3xsmY0v01YJT93pWjigmJ3JcsFHBMzRubslsYB2hTu2nSU66KqstLIAKUQ1c\n" \
        "ih9XtJ+iWE0DwKnlUvc0yiW/G5hmp8LNSOJg6SjTBQWEatSclTvuxS+1Wh1EOXHd\n" \
        "fIn7Q3YEjbwy3sbwRMYIsRkZ9GFT91FTMV6i5uJ0y2cGrfkZIfvuI53iXbtZh3bt\n" \
        "EcjVMgHogI9VRwW2zR2UQXDW7Ae6BsriwGsk+gCOfpMyz4qVZ1EN79R6BhxskOHE\n" \
        "bqkql1G7niIAvX0WnU+4dFrm3Mtw5GY+qv9F0SYZsi7EGB/bhdc2d1vI5Gy2j9v3\n" \
        "0zPPsEODrbpiMViD3a/9Zg8sGN//iX4IdKXyOuT7wljz40d5RcItgjUwxIIXxnWz\n" \
        "flx/IaOlezHQygLyp6a4h9Tw+OGv9l+rWEK3OoE5kI2fNXpcCKKMf6C340F0xGUg\n" \
        "fk/te/o/mxjgNX1pqTehoRuvn7gpMGbaqqPsoJpSdeKolQkOBW5qoZm6i2EXSkVb\n" \
        "xoi1Eb4j0brypkqwYJqa3n+3Sz2CAS1JEk4eZA==\n"                         \
        "-----END CERTIFICATE-----\n"

/**
 * The private key for #mhdt_ACME_CHLNG_A_CERT_PEM
 */
#define mhdt_ACME_CHLNG_A_KEY_PEM                                            \
        "-----BEGIN PRIVATE KEY-----\n"                                      \
        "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\n" \
        "aOxJkk3KdEnf10Zoq7FH9yN/2qxqkXo=\n"                                 \
        "-----END PRIVATE KEY-----\n"

/**
 * The ACME challenge certificate for #mhdt_ACME_CHLNG_B_DOMAIN.
 * ECDSA P-384, CN=test-mhd-server (the same name as the "server" one)
 */
#define mhdt_ACME_CHLNG_B_CERT_PEM                                           \
        "-----BEGIN CERTIFICATE-----\n"                                      \
        "MIICwTCCAkegAwIBAgIUGvDcAsQcCKB24Bkh8T/9jT1RthgwCgYIKoZIzj0EAwMw\n" \
        "ZjELMAkGA1UEBhMCQ0gxDzANBgNVBAgMBkdlbmV2YTEPMA0GA1UEBwwGR2VuZXZh\n" \
        "MRswGQYDVQQKDBJ0ZXN0LWxpYm1pY3JvaHR0cGQxGDAWBgNVBAMMD3Rlc3QtbWhk\n" \
        "LXNlcnZlcjAgFw0yNjA4MzExNDM3MjBaGA8yMTI2MDkwMTE0MzcyMFowZjELMAkG\n" \
        "A1UEBhMCQ0gxDzANBgNVBAgMBkdlbmV2YTEPMA0GA1UEBwwGR2VuZXZhMRswGQYD\n" \
        "VQQKDBJ0ZXN0LWxpYm1pY3JvaHR0cGQxGDAWBgNVBAMMD3Rlc3QtbWhkLXNlcnZl\n" \
        "cjB2MBAGByqGSM49AgEGBSuBBAAiA2IABOAPQQq1PtnjUgXrgNI8TAwWne0hHb20\n" \
        "9W7iopT9VnoKJdIXl071kjXjxo3YOPXgn3BC+jQpG/FiJwCCjFtd0WQA2vRAmSpH\n" \
        "iEXlVx9ZwnxQXfOPyfWOEqglByvQSDKdi6OBszCBsDAfBgNVHSMEGDAWgBTKY8Ch\n" \
        "2pGmjuS0FmSXU8DbmCYrRzAMBgNVHRMBAf8EAjAAMA4GA1UdDwEB/wQEAwIHgDAd\n" \
        "BgNVHREEFjAUghJhY21lLXRlc3QyLmV4YW1wbGUwHQYDVR0OBBYEFMpjwKHakaaO\n" \
        "5LQWZJdTwNuYJitHMDEGCCsGAQUFBwEfAQH/BCIEIIYAoxWrhIsBZAFvbd7j6s/3\n" \
        "2/DdvCio76/5ndU1HeNZMAoGCCqGSM49BAMDA2gAMGUCMCcJqSeM9Vh47njeifnv\n" \
        "U97CIsCB7T/yjv9RdhQWer0GS8+yjIk8hkILLFteviY5owIxANeSQclgdhXG/SGP\n" \
        "dkz2xtjfjvsZMSwJhgA0PQhJ2Ug0WxQcm2vL4w9i9ww21yZIIg==\n"             \
        "-----END CERTIFICATE-----\n"

/**
 * The private key for #mhdt_ACME_CHLNG_B_CERT_PEM
 */
#define mhdt_ACME_CHLNG_B_KEY_PEM                                            \
        "-----BEGIN PRIVATE KEY-----\n"                                      \
        "MIG2AgEAMBAGByqGSM49AgEGBSuBBAAiBIGeMIGbAgEBBDCH3vJW/8METKqnNfLR\n" \
        "S9H2QtUKOFiRShg0QnlSIYMky++m9m/4YHnKC4O7r3a0xpehZANiAATgD0EKtT7Z\n" \
        "41IF64DSPEwMFp3tIR29tPVu4qKU/VZ6CiXSF5dO9ZI148aN2Dj14J9wQvo0KRvx\n" \
        "YicAgoxbXdFkANr0QJkqR4hF5VcfWcJ8UF3zj8n1jhKoJQcr0EgynYs=\n"         \
        "-----END PRIVATE KEY-----\n"

/* *INDENT-ON* */

#endif /* ! MHD_ACME_TEST_CERTS_H */
