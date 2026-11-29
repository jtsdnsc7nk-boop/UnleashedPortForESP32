/* ESP32 port: minimal "expansion" service so Flipper catalog apps that pause the expansion
 * module (expansion_disable/expansion_enable) run unchanged. There is no expansion port on
 * these boards, so there is nothing to pause; the API is kept with no-op bodies. */
#include <furi.h>
#include "../expansion/expansion.h"

struct Expansion {
    bool enabled;
};

static Expansion expansion_esp32_instance = {.enabled = true};

void expansion_enable(Expansion* instance) {
    furi_check(instance);
    instance->enabled = true;
}

void expansion_disable(Expansion* instance) {
    furi_check(instance);
    instance->enabled = false;
}

bool expansion_is_connected(Expansion* instance) {
    furi_check(instance);
    return false;
}

void expansion_set_listen_serial(Expansion* instance, FuriHalSerialId serial_id) {
    furi_check(instance);
    UNUSED(serial_id);
}

void expansion_esp32_on_system_start(void) {
    furi_record_create(RECORD_EXPANSION, &expansion_esp32_instance);
}
