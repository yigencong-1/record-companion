#include <inttypes.h>
#include <stdint.h>
#include "sdkconfig.h"
#include "esp_chip_info.h"
#include "esp_err.h"
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

// No GPIO, SPI, I2C, RGB, display, network or NFC initialization.
// UART0 or USB Serial/JTAG console is selected by the build profile.
static const char *TAG = "HXB_PROBE";

void app_main(void)
{
    esp_chip_info_t info;
    esp_chip_info(&info);
    uint32_t flash_bytes = 0;
    esp_err_t flash_status = esp_flash_get_physical_size(NULL, &flash_bytes);

    ESP_LOGI(TAG, "project=hxb-board-probe-1 sdk=%s", esp_get_idf_version());
    ESP_LOGI(TAG, "model_id=%d cores=%d revision=%d reset_reason=%d",
             info.model, info.cores, info.revision, esp_reset_reason());
    ESP_LOGI(TAG, "physical_flash_probe=%s physical_flash_bytes=%" PRIu32,
             esp_err_to_name(flash_status), flash_bytes);
    ESP_LOGI(TAG, "build_flash_bytes=4194304 mode=DIO frequency=40MHz");
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
    ESP_LOGI(TAG, "console=USB_SERIAL_JTAG reserved_gpio=19,20");
#else
    ESP_LOGI(TAG, "console=UART0 baud=115200 reserved_gpio=43,44");
#endif
    ESP_LOGI(TAG, "PSRAM=NOT_ENABLED; physical PSRAM presence remains unverified");
    ESP_LOGI(TAG, "external_drivers=DISABLED RGB_gpio48=UNTOUCHED");

    uint32_t sequence = 0;
    for (;;) {
        ESP_LOGI(TAG, "heartbeat=%" PRIu32 " uptime_ms=%" PRIi64
                 " internal_free=%u internal_largest=%u",
                 sequence++, esp_timer_get_time() / 1000,
                 (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT),
                 (unsigned)heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT));
        vTaskDelay(pdMS_TO_TICKS(5000));
    }
}
