#ifndef WD_RTT_TRANSPORT_H
#define WD_RTT_TRANSPORT_H
#include <stdint.h>
#include "target.h"
void rtt_transport_start(void);
uint32_t wd_rtt_dropped_chunks(void);
uint32_t wd_rtt_available(void);
bool wd_rtt_transport_status(target_s *, int, const char **);
#endif
