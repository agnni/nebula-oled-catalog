# OLED SSD1309 · 128 × 64

Boxer conserva catalog.json. Cada radio adicional usa su propio directorio y catalog.json. TX12 y TX12 MKII son placas distintas. MT12 es de superficie. No intercambiar binarios. La compilación automática no acredita una prueba física.

El flujo Radios compila las versiones estables del índice de Boxer contra el mismo commit de EdgeTX. Cada seis horas reintenta las placas pendientes de la versión más reciente y después completa las anteriores.

## Fuentes y reproducción

En Releases, descarga sources.tar.gz de oled-vX.Y.Z correspondiente. Contiene EdgeTX y submódulos con las licencias originales y el cambio para Boxer. En una extracción nueva aplica el parche de la carpeta de tu modelo y versión desde la raíz. Ejemplo para Pocket, con el parche en el directorio superior y el entorno ghcr.io/edgetx/edgetx-dev del flujo.

    patch -p1 < ../pocket.patch
    cmake -S . -B build -DPCB=X7 -DPCBREV=POCKET
    cmake --build build --target firmware --parallel 4

Las revisiones son TX12, TX12MK2, ZORRO, POCKET, MT12 y T12MAX. Cada profile.json identifica el commit oficial y el del constructor. Para conservar los metadatos Git de compilación usa el checkout recursivo del tag y el script fleet.py como en el flujo. La versión del contenedor y los datos de compilación pueden cambiar el hash.
