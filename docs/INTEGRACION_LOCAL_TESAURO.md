# Integración local de un módulo terminológico en Lotkat

Este repositorio publica únicamente una herramienta de integración local. **No contiene ni redistribuye el contenido extraído del Tesauro de Biblioteconomía y Documentación (CSIC, 2002).**

## Archivos necesarios

- `tools/Integrar_Tesauro_Local.pyw`: integrador, basado únicamente en la biblioteca estándar de Python.
- `tesauro_csic_2002_import_lotkat.csv`: módulo de datos que el usuario debe obtener por separado y tener derecho a utilizar. Este archivo no se distribuye desde este repositorio.

## Uso en Windows

1. Cierra Lotkat.
2. Descarga `Integrar_Tesauro_Local.pyw`.
3. Coloca junto a él el CSV de importación autorizado, llamado exactamente `tesauro_csic_2002_import_lotkat.csv`.
4. Ejecuta el archivo `.pyw` con Python.
5. Abre Lotkat y comprueba algunos términos y relaciones antes de continuar trabajando.

El integrador intenta obtener el diccionario base desde este repositorio y, si no hay conexión, usa una copia local. Trabaja en `%LOCALAPPDATA%\\BiblioPredict` en Windows, salvo que la variable `BIBLIOPREDICT_DATA_DIR` indique otra carpeta.

## Qué hace

- Conserva las siete columnas del diccionario de Lotkat.
- Integra descriptores y combina sinónimos y relaciones de los términos coincidentes.
- Conserva los pesos ya existentes.
- Crea copias de seguridad antes de reemplazar archivos locales.
- Guarda el corpus combinado en `diccionario.csv` y `diccionario_cache.csv`.
- No modifica ni sube ningún dato a GitHub.

## Derechos de uso

La obra fuente incluye una advertencia expresa contra su reproducción o distribución sin autorización escrita. Antes de compartir el CSV derivado, publicarlo en un repositorio o redistribuirlo, verifica que cuentas con los permisos correspondientes. La publicación de este integrador no implica permiso para distribuir los datos del tesauro.

## Alcance

El script espera un CSV compatible de siete columnas y 914 descriptores preferentes. Si el formato o el recuento no coincide, se detiene para evitar una integración incorrecta.
