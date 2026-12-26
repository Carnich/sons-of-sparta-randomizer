/* The Archipelago reward log: writes a line to the run log whenever the game sets a flag, adds an item, changes the
 * wallet or hands out a reward. It only observes. It also starts the randomizer (sos_ap_swap.cpp). */
#pragma once

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SOS_AP_LOG_STUB_BYTES 49152u

/* Installs before guest execution, all hooks or none. Returns the hook count, 0 when nothing was installed (`message`
 * says why), or a negative number when a rollback failed and the image must not run. */
int sos_ap_log_install(uint8_t *image, uint64_t size, const char *build_key, uint8_t *stubs, size_t stubs_size,
                       char *message, size_t message_size);

#ifdef __cplusplus
}
#endif
