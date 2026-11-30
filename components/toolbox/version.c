#include "version.h"
#include <stdlib.h>
#include <string.h>
#include "fw_version.h"

/* Set by components/toolbox/CMakeLists.txt from git at configure time */
#ifndef FW_GIT_HASH
#define FW_GIT_HASH "unknown"
#endif
#ifndef FW_BUILD_DATE
#define FW_BUILD_DATE __DATE__
#endif
#ifndef FW_GIT_DIRTY
#define FW_GIT_DIRTY 0
#endif

/* See FURI_ESP32_DEV_BUILD in fw_version.h: a dev build shows "Dev <hash> by
 * k0zer0" (both plain string literals at this point, so the compiler just
 * concatenates them) instead of the release version string. */
#if FURI_ESP32_DEV_BUILD
#define FURI_ESP32_DISPLAY_VERSION "Dev " FW_GIT_HASH " by k0zer0"
#else
#define FURI_ESP32_DISPLAY_VERSION FURI_ESP32_FW_VERSION
#endif

struct Version {
    const char* git_hash;
    const char* git_branch;
    const char* git_branch_num;
    const char* build_date;
    const char* version;
    const char* custom_name;
    const char* firmware_origin;
    const char* git_origin;
    uint8_t target;
    bool dirty_flag;
};

static Version firmware_version = {
    .git_hash = FW_GIT_HASH,
    .git_branch = FURI_ESP32_GIT_BRANCH,
    .git_branch_num = "0",
    .build_date = FW_BUILD_DATE,
    .version = FURI_ESP32_DISPLAY_VERSION,
    .custom_name = NULL,
    .firmware_origin = "Unleashed",
    .git_origin = FURI_ESP32_GIT_ORIGIN,
    .target = 32,
    .dirty_flag = FW_GIT_DIRTY,
};

const Version* version_get(void) {
    return &firmware_version;
}

const char* version_get_githash(const Version* v) {
    if(!v) v = version_get();
    return v->git_hash;
}

const char* version_get_gitbranch(const Version* v) {
    if(!v) v = version_get();
    return v->git_branch;
}

const char* version_get_gitbranchnum(const Version* v) {
    if(!v) v = version_get();
    return v->git_branch_num;
}

const char* version_get_builddate(const Version* v) {
    if(!v) v = version_get();
    return v->build_date;
}

const char* version_get_version(const Version* v) {
    if(!v) v = version_get();
    return v->version;
}

const char* version_get_custom_name(const Version* v) {
    if(!v) v = version_get();
    return v->custom_name;
}

void version_set_custom_name(Version* v, const char* name) {
    if(!v) return;
    v->custom_name = name;
}

uint8_t version_get_target(const Version* v) {
    if(!v) v = version_get();
    return v->target;
}

bool version_get_dirty_flag(const Version* v) {
    if(!v) v = version_get();
    return v->dirty_flag;
}

const char* version_get_firmware_origin(const Version* v) {
    if(!v) v = version_get();
    return v->firmware_origin;
}

const char* version_get_git_origin(const Version* v) {
    if(!v) v = version_get();
    return v->git_origin;
}
