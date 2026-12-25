idf_component_register(SRCS "board_probe.c"
                       INCLUDE_DIRS "."
                       REQUIRES esp_system esp_timer spi_flash heap)
