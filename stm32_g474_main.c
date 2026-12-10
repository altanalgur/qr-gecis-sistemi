#include "main.h"
#include <string.h>

/* Arkadasinin Keil projesindeki UART handle'ina gore gerekirse degistir:
   ornek: huart2, huart1 veya hlpuart1 */
extern UART_HandleTypeDef hlpuart1;

/* NUCLEO-G474RE uzerindeki LD2 (PA5) veya cikis pini */
#define KAPI_CIKIS_PORT GPIOA
#define KAPI_CIKIS_PIN  GPIO_PIN_5

#define KAPI_ACIK_SURE_MS 2000

static void Kapiyi_Ac(void)
{
    HAL_GPIO_WritePin(KAPI_CIKIS_PORT, KAPI_CIKIS_PIN, GPIO_PIN_SET);
    HAL_Delay(KAPI_ACIK_SURE_MS);
    HAL_GPIO_WritePin(KAPI_CIKIS_PORT, KAPI_CIKIS_PIN, GPIO_PIN_RESET);

    const char *yanit = "OPEN_OK\r\n";
    HAL_UART_Transmit(&hlpuart1, (uint8_t *)yanit, (uint16_t)strlen(yanit), 100);
}

static void Kapati_Kapat(void)
{
    HAL_GPIO_WritePin(KAPI_CIKIS_PORT, KAPI_CIKIS_PIN, GPIO_PIN_RESET);

    const char *yanit = "DENIED_OK\r\n";
    HAL_UART_Transmit(&hlpuart1, (uint8_t *)yanit, (uint16_t)strlen(yanit), 100);
}

void STM32_Seri_Komut_Isle(void)
{
    uint8_t gelen = 0;

    /* 1 byte okumayi 10 ms zaman asimi ile dene */
    if (HAL_UART_Receive(&hlpuart1, &gelen, 1, 10) == HAL_OK)
    {
        if (gelen == '1')
        {
            Kapiyi_Ac();
        }
        else if (gelen == '0')
        {
            Kapati_Kapat();
        }
        /* Satir sonu karakterleri (\r veya \n) gelirse yoksayilir */
    }
}