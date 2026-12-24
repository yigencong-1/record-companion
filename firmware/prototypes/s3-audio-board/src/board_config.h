#pragma once

// Waveshare schematic 1.1 and mp3_play_03; physical revision is still unverified.
#define BOARD_I2C_SCL 10
#define BOARD_I2C_SDA 11
#define BOARD_I2S_MCLK 12
#define BOARD_I2S_BCLK 13
#define BOARD_I2S_LRCK 14
#define BOARD_I2S_DOUT 16
#define BOARD_SD_CLK 40
#define BOARD_SD_D0 41
#define BOARD_SD_CMD 42
#define BOARD_TCA_ADDR 0x20
#define BOARD_NATIVE_USB_SELECT (1U << 7)
#define BOARD_PA_ENABLE (1U << 8)
#define BOARD_KEYS (7U << 9)
#define AUDIO_RATE 48000
#define AUDIO_INITIAL_VOLUME 5
#define AUDIO_MAX_VOLUME 40

