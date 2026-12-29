# Nebula Fly · Boxer OLED

Catálogo experimental para la RadioMaster Boxer modificada con panel SPI SSD1309 de 128 × 64. Proyecto independiente de EdgeTX y RadioMaster. Uso en banco hasta validar físicamente cada versión. No utilizar en radios LCD de fábrica.

## Funcionamiento

GitHub Actions busca releases estables oficiales cada seis horas y al ejecutar el flujo manualmente. Procesa tags numéricos desde v2.12.6, empezando por el más reciente. Las versiones de prueba, borradores y versiones ya incluidas se omiten. Cada entrada de catalog.json identifica el commit oficial, los dos recursos gráficos y el SHA-256 de su binario. Una compilación correcta no acredita compatibilidad física. No hay imágenes privadas ni datos de usuarios en este catálogo.

## Fuentes y reproducción

Para cada versión publicada, abre Releases y descarga sources.tar.gz. Incluye el árbol EdgeTX con submódulos, sus licencias originales y el cambio en hal.h. Consulta boxer.patch y el script builder.py del commit de automatización indicado en el perfil. En un entorno de desarrollo de EdgeTX con CMake y ARM GCC, extrae el archivo y ejecuta desde la raíz del árbol ya modificado:

```sh
cmake -S . -B build-nebula -DPCB=X7 -DPCBREV=BOXER
cmake --build build-nebula --target firmware --parallel 4
```

Este firmware deriva de [EdgeTX](https://github.com/EdgeTX/edgetx) y se distribuye bajo GNU GPL v2 según los avisos incluidos en el árbol de fuentes. Conserva los avisos de terceros. El cambio activa OLED_SCREEN y SSD1309_LCD para RADIO_BOXER. Referencia del mod [OLEDBOXER](https://github.com/DongkwanYi/OLEDBOXER) de DongkwanYi con crédito a Brain (Y.S. Cho).

No actualices el bootloader para probar gráficos. Antes de utilizar una compilación conserva un respaldo de tus modelos, la tarjeta y un método de recuperación ya probado. El proyecto no garantiza la aptitud para vuelo.

By Geovanni Lima · @agnni.fpv
