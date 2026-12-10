#include <cstdint>

#include "mhd_connection.h"

void probe_timeout_fields(MHD_Connection &c) {
  c.connection_timeout_ms = 100;
  c.last_activity = 0;
}
