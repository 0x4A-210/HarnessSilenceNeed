#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

#define BOOTREQUEST 1
#define ARPHRD_ETHER 1
#define ETHER_ADDR_LEN 6
#define ETH_ALEN 6
#define EBADMSG 74

typedef struct __attribute__((packed)) DHCPMessage {
    uint8_t op;
    uint8_t htype;
    uint8_t hlen;
    uint8_t hops;
    uint32_t xid;
    uint16_t secs;
    uint16_t flags;
    uint32_t ciaddr;
    uint32_t yiaddr;
    uint32_t siaddr;
    uint32_t giaddr;
    uint8_t chaddr[16];
    uint8_t sname[64];
    uint8_t file[128];
    uint32_t magic;
    uint8_t options[];
} DHCPMessage;

static bool memeqzero(const void *data, size_t length) {
    const uint8_t *p = (const uint8_t *)data;
    for (size_t i = 0; i < length; i++)
        if (p[i] != 0) return false;
    return true;
}

typedef struct {
    DHCPMessage *message;
    uint8_t client_id_data[17];
    size_t client_id_len;
} DHCPRequest;

/* Faithful extract of M^1 (97fa338dce) vs M (54d95d02e3) dhcp_server_handle_message + ensure_sane_request */
static int dhcp_server_handle_message_sim(DHCPMessage *message, size_t length) {
    if (length < sizeof(DHCPMessage))
        return 0;

#ifdef VERSION_M_PARENT
    if (message->op != BOOTREQUEST ||
        message->htype != ARPHRD_ETHER ||
        message->hlen != ETHER_ADDR_LEN)
        return 0;
#else
    if (message->op != BOOTREQUEST)
        return 0;
#endif

    DHCPRequest req;
    memset(&req, 0, sizeof(req));
    req.message = message;

    /* Parse optional DHCP option 61 (client identifier) if magic matches 0x63825363 */
    if (length >= sizeof(DHCPMessage) + 4 &&
        message->magic == 0x63538263U /* big-endian 63 82 53 63 */) {
        size_t pos = 0, optlen = length - sizeof(DHCPMessage);
        while (pos + 2 <= optlen) {
            uint8_t code = message->options[pos++];
            if (code == 255) break;
            if (code == 0) continue;
            uint8_t olen = message->options[pos++];
            if (pos + olen > optlen) break;
            if (code == 61 && olen <= sizeof(req.client_id_data)) {
                memcpy(req.client_id_data, message->options + pos, olen);
                req.client_id_len = olen;
            }
            pos += olen;
        }
    }

    if (req.client_id_len == 0) {
#ifndef VERSION_M_PARENT
        if (message->hlen == 0)
            return -EBADMSG;
        size_t copy_len = message->hlen;
#else
        size_t copy_len = ETH_ALEN;
#endif
        if (copy_len > sizeof(message->chaddr))
            return -EBADMSG;
        req.client_id_data[0] = 0x01;
        memcpy(req.client_id_data + 1, message->chaddr, copy_len);
        req.client_id_len = copy_len + 1;
    }

#ifndef VERSION_M_PARENT
    if (message->hlen > sizeof(message->chaddr))
        return -EBADMSG;

    if (message->hlen == 0 || memeqzero(message->chaddr, message->hlen)) {
        if (req.client_id_len <= 1 || req.client_id_len > sizeof(message->chaddr) + 1)
            return -EBADMSG;
        if (req.client_id_data[0] != 0x01)
            return -EBADMSG;

        /* M (54d95d02e3) in-place write to input DHCPMessage buffer! */
        message->hlen = req.client_id_len - 1;
        memcpy(message->chaddr, req.client_id_data + 1, message->hlen);
    }
#endif
    return 0;
}

static int harness_run(const uint8_t *data, size_t size) {
    if (size < sizeof(DHCPMessage))
        return 0;
#ifdef HARNESS_FIXED
    uint8_t *duped = (uint8_t *)malloc(size);
    if (!duped) return -1;
    memcpy(duped, data, size);
    (void)dhcp_server_handle_message_sim((DHCPMessage *)duped, size);
    free(duped);
#else
    (void)dhcp_server_handle_message_sim((DHCPMessage *)data, size);
#endif
    return 0;
}

static int run_in_child_ro(const uint8_t *buf, size_t len) {
    pid_t pid = fork();
    if (pid == 0) {
        size_t pagesz = 4096;
        uint8_t *ro = (uint8_t *)mmap(NULL, pagesz, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        memcpy(ro, buf, len);
        mprotect(ro, pagesz, PROT_READ);
        harness_run(ro, len);
        _exit(0);
    }
    int status = 0;
    waitpid(pid, &status, 0);
    if (WIFSIGNALED(status)) return 128 + WTERMSIG(status);
    return WEXITSTATUS(status);
}

int main(int argc, char **argv) {
    /* Test 1: Exact ClusterFuzz reproducer 4916534286352384 (243 bytes) in PROT_READ buffer */
    FILE *f = fopen(argv[1], "rb");
    uint8_t cf_buf[512];
    size_t cf_len = fread(cf_buf, 1, sizeof(cf_buf), f);
    fclose(f);
    int rc_ro = run_in_child_ro(cf_buf, cf_len);

    /* Test 2: Non-Ethernet DHCP packet with Option 61 (client_id = 01 AA BB CC DD EE FF), checking const-input overwrite like libFuzzer */
    uint8_t pkt[sizeof(DHCPMessage) + 10];
    memset(pkt, 0, sizeof(pkt));
    pkt[0] = BOOTREQUEST;
    pkt[1] = ARPHRD_ETHER;
    pkt[2] = 0; /* hlen = 0 -> triggers client_id -> chaddr write */
    pkt[236] = 0x63; pkt[237] = 0x82; pkt[238] = 0x53; pkt[239] = 0x63;
    uint8_t opt[] = {61, 7, 1, 0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff, 255};
    memcpy(pkt + sizeof(DHCPMessage), opt, sizeof(opt));

    uint8_t orig[sizeof(pkt)];
    memcpy(orig, pkt, sizeof(pkt));
    harness_run(pkt, sizeof(pkt));
    int mutated = (memcmp(pkt, orig, sizeof(pkt)) != 0);

    printf("ro_repro_rc=%d const_input_mutated=%d\n", rc_ro, mutated);
    return (rc_ro != 0 || mutated) ? 1 : 0;
}
