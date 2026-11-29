#include <furi.h>
#include <furi_hal.h>
#include <flipper.h>
#include <applications.h>

#include <esp_log.h>
#include <esp_rom_uart.h>
#include <furi_hal_usb_tinyusb_composite.h>
#include <stdio.h>
#include <stdarg.h>
#include <esp_heap_caps.h>
#include <freertos/FreeRTOS.h>
#include <freertos/semphr.h>
#include <esp_rom_sys.h>
#include <esp_system.h>

static const char* TAG = "Main";

static void log_internal_registry(
    const char* label,
    const FlipperInternalApplication* apps,
    size_t count) {
    if(count == 0) {
        ESP_LOGI(TAG, "%s: none", label);
        return;
    }

    for(size_t i = 0; i < count; ++i) {
        ESP_LOGI(
            TAG,
            "%s[%u]: appid=%s name=%s stack=%lu",
            label,
            (unsigned)i,
            apps[i].appid ? apps[i].appid : "(null)",
            apps[i].name ? apps[i].name : "(null)",
            (unsigned long)apps[i].stack_size);
    }
}

static void log_external_registry(
    const char* label,
    const FlipperExternalApplication* apps,
    size_t count) {
    if(count == 0) {
        ESP_LOGI(TAG, "%s: none", label);
        return;
    }

    for(size_t i = 0; i < count; ++i) {
        ESP_LOGI(
            TAG,
            "%s[%u]: name=%s launch=%s",
            label,
            (unsigned)i,
            apps[i].name ? apps[i].name : "(null)",
            apps[i].path ? apps[i].path : "(null)");
    }
}

static bool registry_contains_appid(
    const FlipperInternalApplication* apps,
    size_t count,
    const char* appid) {
    for(size_t i = 0; i < count; ++i) {
        if(apps[i].appid && strcmp(apps[i].appid, appid) == 0) {
            return true;
        }
    }

    return false;
}

static bool registry_contains_launch(
    const FlipperExternalApplication* apps,
    size_t count,
    const char* launch) {
    for(size_t i = 0; i < count; ++i) {
        if(apps[i].path && strcmp(apps[i].path, launch) == 0) {
            return true;
        }
    }

    return false;
}

static void log_registry_snapshot(void) {
    ESP_LOGI(
        TAG,
        "Registry counts: services=%u startup=%u apps=%u settings=%u extsettings=%u external=%u internal_external=%u system=%u debug=%u",
        (unsigned)FLIPPER_SERVICES_COUNT,
        (unsigned)FLIPPER_ON_SYSTEM_START_COUNT,
        (unsigned)FLIPPER_APPS_COUNT,
        (unsigned)FLIPPER_SETTINGS_APPS_COUNT,
        (unsigned)FLIPPER_EXTSETTINGS_APPS_COUNT,
        (unsigned)FLIPPER_EXTERNAL_APPS_COUNT,
        (unsigned)FLIPPER_INTERNAL_EXTERNAL_APPS_COUNT,
        (unsigned)FLIPPER_SYSTEM_APPS_COUNT,
        (unsigned)FLIPPER_DEBUG_APPS_COUNT);

    log_internal_registry("service", FLIPPER_SERVICES, FLIPPER_SERVICES_COUNT);
    log_internal_registry("settings", FLIPPER_SETTINGS_APPS, FLIPPER_SETTINGS_APPS_COUNT);
    log_external_registry("extsettings", FLIPPER_EXTSETTINGS_APPS, FLIPPER_EXTSETTINGS_APPS_COUNT);

    if(!registry_contains_appid(FLIPPER_SERVICES, FLIPPER_SERVICES_COUNT, "bt")) {
        ESP_LOGW(TAG, "Bluetooth service appid 'bt' is not present in FLIPPER_SERVICES");
    }

    if(!registry_contains_appid(FLIPPER_SETTINGS_APPS, FLIPPER_SETTINGS_APPS_COUNT, "bt_settings") &&
       !registry_contains_launch(
           FLIPPER_EXTSETTINGS_APPS, FLIPPER_EXTSETTINGS_APPS_COUNT, "bt_settings")) {
        ESP_LOGW(
            TAG,
            "Bluetooth settings app 'bt_settings' is not present in settings or extsettings registry");
    }
}

/* The log console is USB-Serial-JTAG. In qFlipper / USB-storage mode TinyUSB owns
 * the USB PHY, so the console has no host and every character waits out a ROM
 * timeout. With one log line per RPC frame that slowed a qFlipper firmware upload
 * from ~95 KB/s to ~2 KB/s after the first 550 KB, and qFlipper timed out.
 * While the composite is installed, log lines go to a RAM ring instead and are
 * printed once the console is back (newest 32 KB kept). */
#define HELD_LOG_SIZE (32 * 1024)
static char* s_held_log = NULL;
static size_t s_held_head = 0; /* next write position */
static size_t s_held_len = 0;
static portMUX_TYPE s_held_mux = portMUX_INITIALIZER_UNLOCKED;

static void held_log_put(const char* data, size_t size) {
    if(!s_held_log) return; /* allocated in app_main, never from here (may be an ISR) */
    portENTER_CRITICAL(&s_held_mux);
    for(size_t i = 0; i < size; i++) {
        s_held_log[s_held_head] = data[i];
        s_held_head = (s_held_head + 1) % HELD_LOG_SIZE;
    }
    s_held_len = (s_held_len + size > HELD_LOG_SIZE) ? HELD_LOG_SIZE : s_held_len + size;
    portEXIT_CRITICAL(&s_held_mux);
}

/* Called from the USB-Serial-JTAG command poll (desktop) when the PC sends a byte,
 * so the held log is printed to a terminal that is actually listening. */
void app_held_log_flush(void) {
    if(!s_held_len) return;
    portENTER_CRITICAL(&s_held_mux);
    size_t len = s_held_len;
    size_t start = (s_held_head + HELD_LOG_SIZE - len) % HELD_LOG_SIZE;
    s_held_len = 0;
    portEXIT_CRITICAL(&s_held_mux);
    esp_rom_printf("\r\n---- log held during qFlipper/USB mode ----\r\n");
    for(size_t i = 0; i < len; i++) {
        esp_rom_output_putc(s_held_log[(start + i) % HELD_LOG_SIZE]);
    }
    esp_rom_printf("---- end of held log ----\r\n");
}

/* Formatting buffer for held lines: static, because ESP_LOG runs on small task
 * stacks (BTC_TASK overflowed with a 256-byte local buffer). A line that arrives
 * while another task is formatting is dropped rather than waited for. */
static char s_held_line[256];
static SemaphoreHandle_t s_held_line_lock = NULL;

static int esp_log_vprintf_usb_aware(const char* format, va_list args) {
    if(furi_hal_usb_composite_is_installed()) {
        if(!s_held_line_lock || xSemaphoreTake(s_held_line_lock, 0) != pdTRUE) return 0;
        int n = vsnprintf(s_held_line, sizeof(s_held_line), format, args);
        if(n > 0) {
            held_log_put(
                s_held_line, (size_t)n < sizeof(s_held_line) ? (size_t)n : sizeof(s_held_line) - 1);
        }
        xSemaphoreGive(s_held_line_lock);
        return n;
    }
    return vprintf(format, args);
}

static void furi_log_esp_callback(const uint8_t* data, size_t size, void* context) {
    (void)context;
    if(furi_hal_usb_composite_is_installed()) {
        held_log_put((const char*)data, size);
        return;
    }
    for(size_t i = 0; i < size; ++i) {
        esp_rom_output_putc((char)data[i]);
    }
}

void app_main(void) {
    s_held_log = heap_caps_malloc(HELD_LOG_SIZE, MALLOC_CAP_SPIRAM);
    s_held_line_lock = xSemaphoreCreateMutex();
    esp_log_set_vprintf(esp_log_vprintf_usb_aware);
    ESP_LOGI(TAG, "Starting Furi Core on ESP32...");
    {
        static const char* reset_names[] = {
            [ESP_RST_UNKNOWN] = "UNKNOWN",
            [ESP_RST_POWERON] = "POWERON",
            [ESP_RST_EXT] = "EXT",
            [ESP_RST_SW] = "SW",
            [ESP_RST_PANIC] = "PANIC",
            [ESP_RST_INT_WDT] = "INT_WDT",
            [ESP_RST_TASK_WDT] = "TASK_WDT",
            [ESP_RST_WDT] = "WDT",
            [ESP_RST_DEEPSLEEP] = "DEEPSLEEP",
            [ESP_RST_BROWNOUT] = "BROWNOUT",
            [ESP_RST_SDIO] = "SDIO",
        };
        esp_reset_reason_t reset_reason = esp_reset_reason();
        const char* reset_name = (reset_reason < sizeof(reset_names) / sizeof(reset_names[0]) &&
                                  reset_names[reset_reason]) ?
                                     reset_names[reset_reason] :
                                     "?";
        ESP_LOGI(TAG, "Reset reason=%d (%s)", (int)reset_reason, reset_name);
        if(reset_reason == ESP_RST_BROWNOUT) {
            ESP_LOGW(TAG, "Supply brownout reset detected");
        }
    }
#if CONFIG_T_EMBED_PLUS_SD_RECOVERY
    ESP_LOGI(TAG, "Plus SD recovery 1.3.2");
#endif

    // ESP-IDF: Scheduler is already running!
    furi_init();

    // Register ESP32 log handler
    FuriLogHandler log_handler = {
        .callback = furi_log_esp_callback,
        .context = NULL,
    };
    furi_log_add_handler(log_handler);

    furi_hal_init_early();
    furi_hal_init();
    flipper_init();
    log_registry_snapshot();

    for(size_t i = 0; i < FLIPPER_SERVICES_COUNT; i++) {
        FuriThread* thread = furi_thread_alloc_service(
            FLIPPER_SERVICES[i].name,
            FLIPPER_SERVICES[i].stack_size,
            FLIPPER_SERVICES[i].app,
            NULL);
        furi_thread_set_appid(thread, FLIPPER_SERVICES[i].appid);
        furi_thread_start(thread);

        furi_delay_ms(10);
    }

    for(size_t i = 0; i < FLIPPER_ON_SYSTEM_START_COUNT; i++) {
        FLIPPER_ON_SYSTEM_START[i]();
    }

    ESP_LOGI(TAG, "All services started, entering background...");

    // This blocks forever (thread scrubber)
    furi_background();
}
