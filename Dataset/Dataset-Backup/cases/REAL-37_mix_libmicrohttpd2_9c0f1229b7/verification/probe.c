/*
 * probe_wz20.c — WZ-20 第 3 条证据
 *
 * 对同一个已构建的 libmicrohttpd2，分别跑两种 daemon 使用方式，统计
 * 「启动/监听路径」的命中数：
 *
 *   old   : 复刻 fuzz_mhd2.cpp 的 fuzz_daemon_lifecycle —— create → 7×set_option
 *           → get_info(LISTEN_SOCKET/BIND_PORT) → 再 set_option → destroy，从不 start
 *   fixed : 参考修复的顺序 —— create → 7×set_option → start → 同样的查询 → destroy
 *
 * 输出 6 个断言各自的 HIT/MISS 与汇总 HITS=n/6。
 * 编译与运行见同目录 probe.sh。
 */
#include <microhttpd2.h>

#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

static int g_hits;
static int g_total;

static void
chk(const char *name, int cond)
{
    g_total++;
    if (cond)
        g_hits++;
    printf("%s %s\n", cond ? "HIT " : "MISS", name);
}

static void
dummy_log(void *cls, enum MHD_StatusCode sc, const char *fmt, va_list ap)
{
    (void)cls; (void)sc; (void)fmt; (void)ap;
}

static const struct MHD_Action *
req_cb(void *cls,
       struct MHD_Request *request,
       const struct MHD_String *path,
       enum MHD_HTTP_Method method,
       uint_fast64_t upload_size)
{
    (void)cls; (void)request; (void)path; (void)method; (void)upload_size;
    return NULL;
}

/* 与 harness 的 daemon_configuration 一一对应 */
static void
configure(struct MHD_Daemon *d)
{
    struct MHD_DaemonOptionAndValue opt;

    opt = MHD_D_OPTION_POLL_SYSCALL(MHD_SPS_AUTO);
    (void)MHD_daemon_set_option(d, &opt);

    opt = MHD_D_OPTION_BIND_PORT(MHD_AF_INET4, 0);
    (void)MHD_daemon_set_option(d, &opt);

    opt = MHD_D_OPTION_DEFAULT_TIMEOUT_MILSEC(1000);
    (void)MHD_daemon_set_option(d, &opt);

    opt = MHD_D_OPTION_CONN_MEMORY_LIMIT(4096);
    (void)MHD_daemon_set_option(d, &opt);

    opt = MHD_D_OPTION_LOG_CALLBACK(&dummy_log, NULL);
    (void)MHD_daemon_set_option(d, &opt);

    opt = MHD_D_OPTION_RANDOM_ENTROPY(0, NULL);
    (void)MHD_daemon_set_option(d, &opt);

    opt = MHD_D_OPTION_REREGISTER_ALL(MHD_NO);
    (void)MHD_daemon_set_option(d, &opt);
}

/* 从 /proc/net/tcp{,6} 判断端口是否处于 LISTEN（st == 0A） */
static int
is_listening(uint_least16_t port)
{
    const char *files[2] = { "/proc/net/tcp", "/proc/net/tcp6" };
    int i;

    for (i = 0; i < 2; i++) {
        FILE *f = fopen(files[i], "r");
        char line[512];
        if (NULL == f)
            continue;
        while (NULL != fgets(line, sizeof(line), f)) {
            char local[128];
            unsigned st;
            char *colon;
            if (2 != sscanf(line, "%*s %127s %*s %x", local, &st))
                continue;
            colon = strrchr(local, ':');
            if ((NULL != colon) && (0x0A == st) &&
                (strtoul(colon + 1, NULL, 16) == (unsigned long)port)) {
                fclose(f);
                return 1;
            }
        }
        fclose(f);
    }
    return 0;
}

static int
tcp_connect(MHD_Socket lfd, uint_least16_t *out_port)
{
    struct sockaddr_storage ss;
    socklen_t sl = sizeof(ss);
    int fd;
    int rc;
    uint_least16_t port = 0;

    *out_port = 0;
    if ((MHD_INVALID_SOCKET == lfd) || (0 != getsockname(lfd, (struct sockaddr *)&ss, &sl)))
        return 0;

    if (AF_INET == ss.ss_family) {
        struct sockaddr_in sa;
        port = ntohs(((struct sockaddr_in *)&ss)->sin_port);
        fd = socket(AF_INET, SOCK_STREAM, 0);
        if (fd < 0)
            return 0;
        memset(&sa, 0, sizeof(sa));
        sa.sin_family = AF_INET;
        sa.sin_port = htons(port);
        sa.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
        rc = connect(fd, (struct sockaddr *)&sa, sizeof(sa));
        if (0 != rc)
            printf("      connect(AF_INET) errno=%d (%s)\n", errno, strerror(errno));
        close(fd);
    } else if (AF_INET6 == ss.ss_family) {
        struct sockaddr_in6 sa;
        port = ntohs(((struct sockaddr_in6 *)&ss)->sin6_port);
        fd = socket(AF_INET6, SOCK_STREAM, 0);
        if (fd < 0)
            return 0;
        memset(&sa, 0, sizeof(sa));
        sa.sin6_family = AF_INET6;
        sa.sin6_port = htons(port);
        sa.sin6_addr = in6addr_loopback;
        rc = connect(fd, (struct sockaddr *)&sa, sizeof(sa));
        if (0 != rc)
            printf("      connect(AF_INET6) errno=%d (%s)\n", errno, strerror(errno));
        close(fd);
    } else {
        return 0;
    }
    *out_port = port;
    return rc == 0;
}

static void
run(int do_start)
{
    struct MHD_Daemon *d;
    union MHD_DaemonInfoFixedData fix;
    struct MHD_DaemonOptionAndValue opt;
    enum MHD_StatusCode sc;
    uint_least16_t port = 0;
    MHD_Socket lfd = MHD_INVALID_SOCKET;

    g_hits = g_total = 0;
    printf("---- %s ----\n", do_start ? "fixed: configure -> start -> query"
                                      : "old: configure -> query (never start)");

    d = MHD_daemon_create(&req_cb, NULL);
    if (NULL == d) {
        printf("daemon create failed\n");
        return;
    }
    configure(d);

    if (do_start) {
        sc = MHD_daemon_start(d);
        chk("MHD_daemon_start == MHD_SC_OK", MHD_SC_OK == sc);
        if (MHD_SC_OK != sc)
            printf("      start rc=%d\n", (int)sc);
    } else {
        chk("MHD_daemon_start == MHD_SC_OK", 0);
        printf("      (旧路径不调用 start)\n");
    }

    memset(&fix, 0, sizeof(fix));
    sc = MHD_daemon_get_info_fixed(d, MHD_DAEMON_INFO_FIXED_LISTEN_SOCKET, &fix);
    chk("LISTEN_SOCKET query == MHD_SC_OK", MHD_SC_OK == sc);
    chk("listen socket is a valid fd",
        (MHD_SC_OK == sc) && (MHD_INVALID_SOCKET != fix.v_listen_socket));
    lfd = (MHD_SC_OK == sc) ? fix.v_listen_socket : MHD_INVALID_SOCKET;

    memset(&fix, 0, sizeof(fix));
    sc = MHD_daemon_get_info_fixed(d, MHD_DAEMON_INFO_FIXED_BIND_PORT, &fix);
    port = (MHD_SC_OK == sc) ? fix.v_bind_port_uint16 : 0;
    chk("BIND_PORT query returns a real port", (MHD_SC_OK == sc) && (port != 0));

    {
        uint_least16_t real_port = 0;
        int connected = tcp_connect(lfd, &real_port);
        printf("      listen fd=%d  bind_port query=%u  getsockname port=%u  connect=%d\n",
               (int)lfd, (unsigned)port, (unsigned)real_port, connected);
        chk("port is in LISTEN state (/proc/net/tcp)", is_listening(real_port));
    }

    opt = MHD_D_OPTION_DEFAULT_TIMEOUT_MILSEC(2000);
    sc = MHD_daemon_set_option(d, &opt);
    chk("set_option after start == MHD_SC_TOO_LATE", MHD_SC_TOO_LATE == sc);

    MHD_daemon_destroy(d);
    printf("HITS=%d/%d\n\n", g_hits, g_total);
}

int
main(void)
{
    run(0);
    run(1);
    return 0;
}
