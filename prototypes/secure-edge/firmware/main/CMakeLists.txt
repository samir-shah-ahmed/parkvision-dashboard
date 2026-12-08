idf_component_register(SRCS "main.c" INCLUDE_DIRS "." EMBED_TXTFILES "ca.crt" "camera.crt" "camera.key" REQUIRES esp_wifi esp_event esp_netif nvs_flash esp_http_client lwip)
