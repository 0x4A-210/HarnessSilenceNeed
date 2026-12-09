// WZ 探针：复刻 oss-fuzz H^1 版 fuzz_daemon_connection.cpp 的两处调用形态
#include <cstddef>
struct MHD_Connection;

extern "C" {
#include "mhd_send.h"
}

void probe_nodelay(struct MHD_Connection *connection) {
  mhd_connection_set_nodelay_state(connection, true);
}

void probe_cork(struct MHD_Connection *connection, bool is_cork) {
  mhd_connection_set_cork_state(connection, is_cork);
}
