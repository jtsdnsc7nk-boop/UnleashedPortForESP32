/*
 * ESP32 port of Unleashed's Remote Analyzer (GPLv3, @xMasterX).
 *
 * Upstream ships each secondary screen as a .fal embedded in the .fap and maps
 * it on demand through PluginManager. The ESP32 port's buildFap.sh has no
 * fal_embedded support, and the T-Embed has PSRAM to spare, so the three
 * plugins are linked straight into the .fap and this loader just resolves the
 * requested descriptor from a static table. The scene code is unchanged.
 */
#include "ra_plugin_loader.h"

#include <string.h>
#include <flipper_application/flipper_application.h>

#define TAG "RaPluginLoader"

const FlipperAppPluginDescriptor* remote_analyzer_fa_ep(void);
const FlipperAppPluginDescriptor* remote_analyzer_raw_ep(void);
const FlipperAppPluginDescriptor* remote_analyzer_about_ep(void);

typedef const FlipperAppPluginDescriptor* (*RaPluginEp)(void);

static const RaPluginEp ra_plugins[] = {
    remote_analyzer_fa_ep,
    remote_analyzer_raw_ep,
    remote_analyzer_about_ep,
};

struct RaPluginLoader {
    const FlipperAppPluginDescriptor* descriptor;
};

static struct RaPluginLoader ra_plugin_loader_slot;

RaPluginLoader* ra_plugin_loader_load(
    const char* app_id,
    uint32_t api_version,
    const char* path,
    const void** entry_point) {
    furi_assert(entry_point);
    UNUSED(path);
    *entry_point = NULL;

    for(size_t i = 0; i < COUNT_OF(ra_plugins); i++) {
        const FlipperAppPluginDescriptor* d = ra_plugins[i]();
        if(strcmp(d->appid, app_id) == 0 && d->ep_api_version == api_version) {
            ra_plugin_loader_slot.descriptor = d;
            *entry_point = d->entry_point;
            return &ra_plugin_loader_slot;
        }
    }

    FURI_LOG_E(TAG, "No linked plugin %s v%lu", app_id, api_version);
    return NULL;
}

void ra_plugin_loader_unload(RaPluginLoader* loader) {
    if(loader) loader->descriptor = NULL;
}
