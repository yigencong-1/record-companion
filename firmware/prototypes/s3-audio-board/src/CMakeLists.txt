idf_component_register(SRCS "main.c" INCLUDE_DIRS "."
    REQUIRES esp_driver_i2c esp_driver_i2s esp_driver_gpio esp_driver_usb_serial_jtag
    fatfs sdmmc esp_system esp_timer spi_flash esp_codec_dev esp_audio_simple_player gmf_core
    PRIV_REQUIRES esp_app_format)

