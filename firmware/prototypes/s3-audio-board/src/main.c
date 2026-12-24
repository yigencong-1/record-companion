#include <inttypes.h>
#include <stdio.h>
#include <stdatomic.h>
#include <string.h>
#include <sys/stat.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/i2s_std.h"
#include "driver/sdmmc_host.h"
#include "driver/usb_serial_jtag.h"
#include "esp_audio_simple_player.h"
#include "esp_app_desc.h"
#include "esp_chip_info.h"
#include "esp_check.h"
#include "esp_codec_dev.h"
#include "esp_codec_dev_defaults.h"
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_vfs_fat.h"
#include "board_config.h"

static const char *TAG = "s3_baseline";
static i2c_master_bus_handle_t bus;
static i2c_master_dev_handle_t expander;
static i2s_chan_handle_t tx;
static esp_codec_dev_handle_t codec;
static esp_asp_handle_t player;
static SemaphoreHandle_t io_lock;
static uint16_t outputs;
static unsigned volume = AUDIO_INITIAL_VOLUME;
static bool sd_ready;
static bool audio_blocked;
static bool player_started;
static unsigned stage; // 0: SD only, 1: WAV selected, 2: MP3/keys enabled.
static atomic_bool playback_fault;
static atomic_uint_least32_t writes, write_errors, long_writes, player_errors, max_write_us;
static uint32_t key_events;
static uint32_t command_seq;
static atomic_uint_least32_t event_seq;
static int64_t session_start_us;

static esp_err_t exp_read(uint8_t reg, uint16_t *value)
{
    uint8_t bytes[2];
    esp_err_t err = i2c_master_transmit_receive(expander, &reg, 1, bytes, 2, 100);
    if (err == ESP_OK) *value = bytes[0] | ((uint16_t)bytes[1] << 8);
    return err;
}

static esp_err_t exp_write(uint8_t reg, uint16_t value)
{
    const uint8_t bytes[] = {reg, value & 0xff, value >> 8};
    return i2c_master_transmit(expander, bytes, sizeof(bytes), 100);
}

static esp_err_t amp_set(bool enable)
{
    xSemaphoreTake(io_lock, portMAX_DELAY);
    uint16_t next = enable ? outputs | BOARD_PA_ENABLE : outputs & ~BOARD_PA_ENABLE;
    esp_err_t err = exp_write(2, next);
    if (err == ESP_OK) outputs = next;
    xSemaphoreGive(io_lock);
    if (err != ESP_OK) ESP_LOGE(TAG, "PA control failed: %s", esp_err_to_name(err));
    return err;
}

static esp_err_t board_init(void)
{
    io_lock = xSemaphoreCreateMutex();
    if (!io_lock) return ESP_ERR_NO_MEM;
    i2c_master_bus_config_t cfg = {
        .i2c_port = I2C_NUM_0, .scl_io_num = BOARD_I2C_SCL,
        .sda_io_num = BOARD_I2C_SDA, .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7, .flags.enable_internal_pullup = true,
    };
    ESP_RETURN_ON_ERROR(i2c_new_master_bus(&cfg, &bus), TAG, "I2C init");
    i2c_device_config_t dev = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = BOARD_TCA_ADDR,
        .scl_speed_hz = 100000,
    };
    ESP_RETURN_ON_ERROR(i2c_master_bus_add_device(bus, &dev, &expander), TAG, "TCA add");
    ESP_RETURN_ON_ERROR(exp_read(2, &outputs), TAG, "TCA output read");
    // Keep the USB mux on GPIO19/20 and the amplifier off before enabling outputs.
    outputs &= ~(BOARD_NATIVE_USB_SELECT | BOARD_PA_ENABLE);
    ESP_RETURN_ON_ERROR(exp_write(2, outputs), TAG, "TCA safe latch");
    uint16_t dirs;
    ESP_RETURN_ON_ERROR(exp_read(6, &dirs), TAG, "TCA direction read");
    dirs = (dirs | BOARD_KEYS) & ~(BOARD_NATIVE_USB_SELECT | BOARD_PA_ENABLE);
    ESP_RETURN_ON_ERROR(exp_write(6, dirs), TAG, "TCA direction write");
    uint16_t polarity;
    ESP_RETURN_ON_ERROR(exp_read(4, &polarity), TAG, "TCA polarity read");
    ESP_RETURN_ON_ERROR(exp_write(4, polarity & ~BOARD_KEYS), TAG, "TCA active-low keys");
    ESP_RETURN_ON_ERROR(i2c_master_probe(bus, 0x18, 100), TAG, "ES8311 probe");
    ESP_LOGI(TAG, "I2C/TCA/ES8311 ACK; USB select low; amplifier disabled");
    return ESP_OK;
}

static void sd_init(void)
{
    sdmmc_host_t host = SDMMC_HOST_DEFAULT();
    host.max_freq_khz = SDMMC_FREQ_DEFAULT;
    sdmmc_slot_config_t slot = SDMMC_SLOT_CONFIG_DEFAULT();
    slot.width = 1;
    slot.clk = BOARD_SD_CLK;
    slot.cmd = BOARD_SD_CMD;
    slot.d0 = BOARD_SD_D0;
    slot.flags |= SDMMC_SLOT_FLAG_INTERNAL_PULLUP;
    esp_vfs_fat_sdmmc_mount_config_t mount = {
        .format_if_mount_failed = false, .max_files = 4, .allocation_unit_size = 16 * 1024,
    };
    sdmmc_card_t *card;
    esp_err_t err = esp_vfs_fat_sdmmc_mount("/sdcard", &host, &slot, &mount, &card);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "SD mount failed: %s; card was not formatted", esp_err_to_name(err));
        return;
    }
    sd_ready = true;
    ESP_LOGI(TAG, "SD mounted 1-bit FAT; capacity_MiB=%" PRIu64,
             ((uint64_t)card->csd.capacity * card->csd.sector_size) / (1024 * 1024));
    const char *paths[] = {"/sdcard/test.wav", "/sdcard/test.mp3"};
    for (unsigned i = 0; i < 2; ++i) {
        FILE *f = fopen(paths[i], "rb");
        if (!f) { ESP_LOGW(TAG, "fixture %u missing", i); continue; }
        uint8_t header[12];
        size_t count = fread(header, 1, sizeof(header), f);
        struct stat st;
        if (fstat(fileno(f), &st) == 0)
            ESP_LOGI(TAG, "fixture %u bytes=%ld header_read=%u", i, (long)st.st_size, (unsigned)count);
        fclose(f);
    }
}

static int pcm_out(uint8_t *data, int size, void *ctx)
{
    (void)ctx;
    if (playback_fault) return -1;
    int64_t begin = esp_timer_get_time();
    int err = esp_codec_dev_write(codec, data, size);
    uint32_t elapsed = (uint32_t)(esp_timer_get_time() - begin);
    ++writes;
    if (elapsed > max_write_us) max_write_us = elapsed;
    if (elapsed > 100000) ++long_writes;
    if (err != ESP_CODEC_DEV_OK) {
        ++write_errors;
        playback_fault = true;
        amp_set(false);
        ESP_LOGE(TAG, "PCM write failed: %d", err);
        return -1;
    }
    return 0;
}

static int player_event(esp_asp_event_pkt_t *event, void *ctx)
{
    (void)ctx;
    if (event->type == ESP_ASP_EVENT_TYPE_MUSIC_INFO &&
        event->payload_size == sizeof(esp_asp_music_info_t)) {
        esp_asp_music_info_t info;
        memcpy(&info, event->payload, sizeof(info));
        ESP_LOGI(TAG, "event_seq=%" PRIu32 " event=MUSIC_INFO rate=%d channels=%u bits=%u bitrate=%d",
                 ++event_seq, info.sample_rate, info.channels, info.bits, info.bitrate);
    }
    if (event->type == ESP_ASP_EVENT_TYPE_STATE && event->payload_size == sizeof(esp_asp_state_t)) {
        esp_asp_state_t state;
        memcpy(&state, event->payload, sizeof(state));
        ESP_LOGI(TAG, "event_seq=%" PRIu32 " event=STATE raw_state=%s",
                 ++event_seq, esp_audio_simple_player_state_to_str(state));
        if (state == ESP_ASP_STATE_ERROR) { ++player_errors; playback_fault = true; }
        if (state == ESP_ASP_STATE_FINISHED || state == ESP_ASP_STATE_STOPPED ||
            state == ESP_ASP_STATE_ERROR) amp_set(false);
    }
    return 0;
}

static esp_err_t audio_init(void)
{
    i2s_chan_config_t chan = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    ESP_RETURN_ON_ERROR(i2s_new_channel(&chan, &tx, NULL), TAG, "I2S channel");
    i2s_std_config_t cfg = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(AUDIO_RATE),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO),
        .gpio_cfg = { .mclk = BOARD_I2S_MCLK, .bclk = BOARD_I2S_BCLK,
            .ws = BOARD_I2S_LRCK, .dout = BOARD_I2S_DOUT, .din = I2S_GPIO_UNUSED },
    };
    ESP_RETURN_ON_ERROR(i2s_channel_init_std_mode(tx, &cfg), TAG, "I2S mode");
    audio_codec_i2s_cfg_t data_cfg = { .port = I2S_NUM_0, .tx_handle = tx };
    audio_codec_i2c_cfg_t ctrl_cfg = { .addr = ES8311_CODEC_DEFAULT_ADDR, .bus_handle = bus };
    es8311_codec_cfg_t chip_cfg = {
        .codec_mode = ESP_CODEC_DEV_WORK_MODE_DAC,
        .ctrl_if = audio_codec_new_i2c_ctrl(&ctrl_cfg),
        .gpio_if = audio_codec_new_gpio(), .pa_pin = -1, .use_mclk = true,
    };
    const audio_codec_data_if_t *data = audio_codec_new_i2s_data(&data_cfg);
    if (!chip_cfg.ctrl_if || !chip_cfg.gpio_if || !data) return ESP_ERR_NO_MEM;
    const audio_codec_if_t *chip = es8311_codec_new(&chip_cfg);
    if (!chip) return ESP_FAIL;
    esp_codec_dev_cfg_t dev_cfg = { .codec_if = chip, .data_if = data, .dev_type = ESP_CODEC_DEV_TYPE_OUT };
    codec = esp_codec_dev_new(&dev_cfg);
    if (!codec) return ESP_ERR_NO_MEM;
    esp_codec_dev_sample_info_t format = { .sample_rate = AUDIO_RATE, .channel = 1, .bits_per_sample = 16 };
    if (esp_codec_dev_open(codec, &format) != ESP_CODEC_DEV_OK ||
        esp_codec_dev_set_out_vol(codec, volume) != ESP_CODEC_DEV_OK) return ESP_FAIL;
    esp_asp_cfg_t player_cfg = { .out = { .cb = pcm_out } };
    if (esp_audio_simple_player_new(&player_cfg, &player) != ESP_GMF_ERR_OK) return ESP_FAIL;
    if (esp_audio_simple_player_set_event(player, player_event, NULL) != ESP_GMF_ERR_OK) return ESP_FAIL;
    ESP_LOGI(TAG, "output=48000Hz/16-bit/mono; volume=%u%%; PA still disabled", volume);
    return ESP_OK;
}

static void stats(void)
{
    ESP_LOGI(TAG, "uptime_s=%" PRIi64 " stage=%u PCM_writes=%" PRIu32 " write_errors=%" PRIu32
             " writes_over_100ms=%" PRIu32 " max_write_us=%" PRIu32 " player_errors=%" PRIu32
             " key_events=%" PRIu32 " min_internal_heap=%u session_s=%" PRIi64,
             esp_timer_get_time() / 1000000, stage, writes, write_errors, long_writes,
             max_write_us, player_errors, key_events,
             (unsigned)heap_caps_get_minimum_free_size(MALLOC_CAP_INTERNAL),
             session_start_us ? (esp_timer_get_time() - session_start_us) / 1000000 : 0);
}

static esp_err_t stop_audio(void)
{
    esp_err_t amp_err = amp_set(false);
    if (!player_started) return amp_err;
    esp_asp_state_t state;
    if (esp_audio_simple_player_get_state(player, &state) != ESP_GMF_ERR_OK) return ESP_FAIL;
    // run() is asynchronous. NONE may mean an accepted start has not entered RUNNING.
    // Reject this transition rather than reporting a successful stop while a start is pending.
    if (state == ESP_ASP_STATE_NONE) return ESP_ERR_INVALID_STATE;
    esp_gmf_err_t err = esp_audio_simple_player_stop(player);
    if (err != ESP_GMF_ERR_OK) {
        ESP_LOGE(TAG, "backend_op=STOP code=%d", err);
        audio_blocked = true;
        return ESP_FAIL;
    }
    return amp_err;
}

static esp_err_t play_file(bool mp3)
{
    if (!sd_ready || (mp3 && stage < 1)) {
        ESP_LOGW(TAG, "SD required; select WAV before MP3"); return ESP_ERR_INVALID_STATE;
    }
    const char *path = mp3 ? "/sdcard/test.mp3" : "/sdcard/test.wav";
    FILE *f = fopen(path, "rb");
    if (!f) { ESP_LOGE(TAG, "preflight=FILE_OPEN_FAILED"); return ESP_ERR_NOT_FOUND; }
    fclose(f);
    if (audio_blocked) { ESP_LOGE(TAG, "audio blocked after backend failure; reset required"); return ESP_ERR_INVALID_STATE; }
    if (!player && audio_init() != ESP_OK) {
        audio_blocked = true;
        amp_set(false); ESP_LOGE(TAG, "audio init failed; reset before retry"); return ESP_FAIL;
    }
    esp_err_t stop_err = stop_audio();
    if (stop_err != ESP_OK) {
        ESP_LOGE(TAG, "cannot start new file: stop result=%s", esp_err_to_name(stop_err)); return stop_err;
    }
    playback_fault = false;
    const char *uri = mp3 ? "file://sdcard/test.mp3" : "file://sdcard/test.wav";
    esp_err_t amp_err = amp_set(true);
    if (amp_err != ESP_OK) return amp_err;
    vTaskDelay(pdMS_TO_TICKS(10));
    esp_gmf_err_t err = esp_audio_simple_player_run(player, uri, NULL);
    if (err != ESP_GMF_ERR_OK) {
        ++player_errors; audio_blocked = true; amp_set(false);
        ESP_LOGE(TAG, "backend_op=RUN code=%d; reset before retry", err); return ESP_FAIL;
    }
    player_started = true;
    stage = mp3 ? 2 : 1;
    session_start_us = esp_timer_get_time();
    ESP_LOGI(TAG, "selected=%s; stage is sequence tracking, not a pass result", mp3 ? "MP3" : "WAV");
    return ESP_OK; // Request accepted; RUNNING/PCM and actual sound are separate evidence.
}

static esp_err_t change_volume(int delta)
{
    if (!codec || audio_blocked) return ESP_ERR_INVALID_STATE;
    int next = (int)volume + delta;
    if (next < 0) next = 0;
    if (next > AUDIO_MAX_VOLUME) next = AUDIO_MAX_VOLUME;
    int err = esp_codec_dev_set_out_vol(codec, next);
    if (err == ESP_CODEC_DEV_OK) { volume = next; ESP_LOGI(TAG, "volume=%u%%", volume); }
    else ESP_LOGE(TAG, "volume change failed: %d", err);
    return err == ESP_CODEC_DEV_OK ? ESP_OK : ESP_FAIL;
}

static esp_err_t pause_audio(void)
{
    if (!player_started || audio_blocked) return ESP_ERR_INVALID_STATE;
    esp_asp_state_t state;
    if (esp_audio_simple_player_get_state(player, &state) != ESP_GMF_ERR_OK) return ESP_FAIL;
    if (state == ESP_ASP_STATE_PAUSED) return ESP_OK; // Repeated PAUSE never resumes.
    if (state != ESP_ASP_STATE_RUNNING) return ESP_ERR_INVALID_STATE;
    esp_err_t amp_err = amp_set(false);
    esp_gmf_err_t err = esp_audio_simple_player_pause(player);
    if (err != ESP_GMF_ERR_OK) {
        ESP_LOGE(TAG, "backend_op=PAUSE code=%d", err); return ESP_FAIL;
    }
    return amp_err;
}

static esp_err_t resume_audio(void)
{
    if (!player_started || audio_blocked || playback_fault) return ESP_ERR_INVALID_STATE;
    esp_asp_state_t state;
    if (esp_audio_simple_player_get_state(player, &state) != ESP_GMF_ERR_OK) return ESP_FAIL;
    if (state == ESP_ASP_STATE_RUNNING) return ESP_OK;
    if (state != ESP_ASP_STATE_PAUSED) return ESP_ERR_INVALID_STATE;
    esp_err_t amp_err = amp_set(true);
    if (amp_err != ESP_OK) return amp_err;
    esp_gmf_err_t err = esp_audio_simple_player_resume(player);
    if (err != ESP_GMF_ERR_OK) {
        amp_set(false); ESP_LOGE(TAG, "backend_op=RESUME code=%d", err); return ESP_FAIL;
    }
    return ESP_OK;
}

static esp_err_t toggle_pause(void)
{
    if (!player_started) return ESP_ERR_INVALID_STATE;
    esp_asp_state_t state;
    if (esp_audio_simple_player_get_state(player, &state) != ESP_GMF_ERR_OK) return ESP_FAIL;
    if (state == ESP_ASP_STATE_RUNNING) return pause_audio();
    if (state == ESP_ASP_STATE_PAUSED) return resume_audio();
    if (state == ESP_ASP_STATE_FINISHED || state == ESP_ASP_STATE_STOPPED) return play_file(stage == 2);
    return ESP_ERR_INVALID_STATE;
}

static void poll_keys(void)
{
    static uint16_t candidate = BOARD_KEYS, stable = BOARD_KEYS;
    static int64_t candidate_since;
    static int64_t last_poll;
    int64_t now = esp_timer_get_time();
    if (stage < 2 || now - last_poll < 10000) return;
    last_poll = now;
    uint16_t value;
    xSemaphoreTake(io_lock, portMAX_DELAY);
    esp_err_t err = exp_read(0, &value);
    xSemaphoreGive(io_lock);
    if (err != ESP_OK) { ESP_LOGE(TAG, "key read failed: %s", esp_err_to_name(err)); return; }
    value &= BOARD_KEYS;
    if (value != candidate) { candidate = value; candidate_since = now; }
    if (candidate != stable && now - candidate_since >= 30000) {
        uint16_t pressed = stable & ~candidate;
        stable = candidate;
        for (unsigned i = 0; i < 3; ++i) {
            if (!(pressed & (1U << (9 + i)))) continue;
            ++key_events;
            ESP_LOGI(TAG, "key=%u", i + 1);
            esp_err_t result = i == 0 ? toggle_pause() : change_volume(i == 1 ? -5 : 5);
            ESP_LOGI(TAG, "key_result=%s", esp_err_to_name(result));
        }
    }
}

static void command(const char *line)
{
    const char *name = "UNKNOWN";
    esp_err_t result = ESP_ERR_NOT_SUPPORTED;
    if (!strcmp(line, "wav")) { name = "WAV"; result = play_file(false); }
    else if (!strcmp(line, "mp3")) { name = "MP3"; result = play_file(true); }
    else if (!strcmp(line, "play")) { name = "PLAY"; result = stage ? play_file(stage == 2) : ESP_ERR_INVALID_STATE; }
    else if (!strcmp(line, "pause")) { name = "PAUSE"; result = pause_audio(); }
    else if (!strcmp(line, "resume")) { name = "RESUME"; result = resume_audio(); }
    else if (!strcmp(line, "toggle")) { name = "TOGGLE"; result = toggle_pause(); }
    else if (!strcmp(line, "stop")) { name = "STOP"; result = stop_audio(); }
    else if (!strcmp(line, "+")) { name = "VOLUME_UP"; result = change_volume(5); }
    else if (!strcmp(line, "-")) { name = "VOLUME_DOWN"; result = change_volume(-5); }
    else if (!strcmp(line, "stats")) { name = "STATS"; stats(); result = ESP_OK; }
    else if (!strcmp(line, "next")) {
        name = "NEXT";
        ESP_LOGW(TAG, "NEXT requires a catalog/controller; selection and playback unchanged");
    } else ESP_LOGI(TAG, "commands: wav mp3 play pause resume toggle stop + - stats next (newline terminated)");
    ESP_LOGI(TAG, "command_seq=%" PRIu32 " cmd=%s result=%s", ++command_seq, name, esp_err_to_name(result));
}

void app_main(void)
{
    setvbuf(stdout, NULL, _IONBF, 0);
    esp_chip_info_t chip;
    esp_chip_info(&chip);
    uint32_t flash_size = 0;
    esp_err_t flash_err = esp_flash_get_physical_size(NULL, &flash_size);
    ESP_LOGI(TAG, "baseline=%s idf=%s cores=%u revision=%u reset_reason=%d",
             esp_app_get_description()->version, esp_get_idf_version(), chip.cores, chip.revision, esp_reset_reason());
    ESP_LOGI(TAG, "flash_probe=%s physical_flash_bytes=%" PRIu32 " configured_flash_bytes=4194304 PSRAM=disabled/unverified radio=not_initialized",
             esp_err_to_name(flash_err), flash_size);
    esp_err_t err = board_init();
    if (err != ESP_OK) { ESP_LOGE(TAG, "board init failed: %s; playback blocked", esp_err_to_name(err)); return; }
    sd_init();
    usb_serial_jtag_driver_config_t usb = { .tx_buffer_size = 1024, .rx_buffer_size = 256 };
    err = usb_serial_jtag_driver_install(&usb);
    if (err != ESP_OK) { ESP_LOGE(TAG, "USB input init failed: %s", esp_err_to_name(err)); return; }
    ESP_LOGI(TAG, "stage=SD-only; send wav after checking SD; send mp3 after listening to WAV");
    char line[32];
    unsigned used = 0;
    bool overflow = false;
    int64_t last_stats = esp_timer_get_time();
    for (;;) {
        uint8_t c;
        if (usb_serial_jtag_read_bytes(&c, 1, pdMS_TO_TICKS(10)) > 0) {
            if (c == '\r' || c == '\n') {
                if (used && !overflow) { line[used] = 0; command(line); }
                used = 0; overflow = false;
            } else if (used < sizeof(line) - 1) line[used++] = c;
            else overflow = true;
        }
        poll_keys();
        if (esp_timer_get_time() - last_stats >= 10000000) {
            stats(); last_stats = esp_timer_get_time();
        }
    }
}

