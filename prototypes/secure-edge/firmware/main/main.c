#include <stdio.h>
#include <string.h>
#include <time.h>
#include <sys/time.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/event_groups.h"
#include "esp_camera.h"
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "nvs_flash.h"
#include "esp_http_client.h"
#include "esp_sntp.h"
#include "esp_random.h"
#include "settings.h"
extern const char ca[] asm("_binary_ca_crt_start");
extern const char cert[] asm("_binary_camera_crt_start");
extern const char key[] asm("_binary_camera_key_start");
static EventGroupHandle_t wifi;
static void events(void *arg, esp_event_base_t base,int32_t id,void *data){
 if(base==WIFI_EVENT && id==WIFI_EVENT_STA_START) esp_wifi_connect();
 if(base==WIFI_EVENT && id==WIFI_EVENT_STA_DISCONNECTED){xEventGroupClearBits(wifi,1);esp_wifi_connect();}
 if(base==IP_EVENT && id==IP_EVENT_STA_GOT_IP) xEventGroupSetBits(wifi,1);
}
void app_main(void){
 ESP_ERROR_CHECK(nvs_flash_init()); ESP_ERROR_CHECK(esp_netif_init()); ESP_ERROR_CHECK(esp_event_loop_create_default()); esp_netif_create_default_wifi_sta(); wifi=xEventGroupCreate();
 wifi_init_config_t init=WIFI_INIT_CONFIG_DEFAULT(); ESP_ERROR_CHECK(esp_wifi_init(&init));
 ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT,ESP_EVENT_ANY_ID,events,NULL)); ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT,IP_EVENT_STA_GOT_IP,events,NULL));
 wifi_config_t wc={.sta={.ssid=WIFI_SSID,.password=WIFI_PASSWORD,.threshold.authmode=WIFI_AUTH_WPA2_PSK}}; ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA)); ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA,&wc)); ESP_ERROR_CHECK(esp_wifi_start());
 xEventGroupWaitBits(wifi,1,pdFALSE,pdTRUE,portMAX_DELAY);
 esp_sntp_setoperatingmode(SNTP_OPMODE_POLL); esp_sntp_setservername(0,"pool.ntp.org"); esp_sntp_init();
 // AI Thinker ESP32-CAM pinout; change for other boards.
 camera_config_t c={.pin_pwdn=32,.pin_reset=-1,.pin_xclk=0,.pin_sccb_sda=26,.pin_sccb_scl=27,.pin_d7=35,.pin_d6=34,.pin_d5=39,.pin_d4=36,.pin_d3=21,.pin_d2=19,.pin_d1=18,.pin_d0=5,.pin_vsync=25,.pin_href=23,.pin_pclk=22,.xclk_freq_hz=20000000,.ledc_timer=LEDC_TIMER_0,.ledc_channel=LEDC_CHANNEL_0,.pixel_format=PIXFORMAT_JPEG,.frame_size=FRAMESIZE_VGA,.jpeg_quality=12,.fb_count=1,.fb_location=CAMERA_FB_IN_PSRAM,.grab_mode=CAMERA_GRAB_WHEN_EMPTY}; ESP_ERROR_CHECK(esp_camera_init(&c));
 esp_http_client_config_t hc={.url=EDGE_URL,.cert_pem=ca,.client_cert_pem=cert,.client_key_pem=key,.timeout_ms=5000,.disable_auto_redirect=true};
 esp_http_client_handle_t http=esp_http_client_init(&hc);
 int64_t previous=-1;
 while(1){
  struct timeval tv; gettimeofday(&tv,NULL); int64_t ms=(int64_t)tv.tv_sec*1000+tv.tv_usec/1000, period=PERIOD_SECONDS*1000, phase=CAMERA_SLOT*period/CAMERA_COUNT;
  int64_t cycle=(ms-phase)/period;
  if(tv.tv_sec<1700000000 || !(xEventGroupGetBits(wifi)&1) || cycle==previous){vTaskDelay(pdMS_TO_TICKS(100));continue;}
  if((ms-phase)%period>500){previous=cycle;continue;} previous=cycle;
  camera_fb_t *fb=esp_camera_fb_get(); if(!fb)continue;
  if(fb->len<=500000){char stamp[32],id[40]; snprintf(stamp,sizeof stamp,"%lld",(long long)time(NULL)); snprintf(id,sizeof id,"%08lx-%08lx-%08lx",(unsigned long)esp_random(),(unsigned long)esp_random(),(unsigned long)esp_random());
   esp_http_client_set_method(http,HTTP_METHOD_POST); esp_http_client_set_header(http,"Content-Type","image/jpeg");esp_http_client_set_header(http,"X-Capture-Time",stamp);esp_http_client_set_header(http,"X-Frame-ID",id);esp_http_client_set_post_field(http,(const char*)fb->buf,fb->len);esp_http_client_perform(http);esp_http_client_set_post_field(http,NULL,0);
  }
  memset(fb->buf,0,fb->len);esp_camera_fb_return(fb);
 }
}
