# Medición de la latencia de la capa GraphQL

Esta carpeta mide el tiempo que tarda la capa GraphQL (`../capa-graphql`) en responder cada consulta, con y sin caché. Corresponde a la medición del apartado 5.6 de la memoria (Tabla 13) y es la evidencia del requisito RNF-06. Este documento explica qué se mide, los requisitos previos y los comandos, los archivos de salida y los resultados obtenidos.

## Qué mide

El script ejecuta las 20 consultas de extremo a extremo de `capa-graphql/prueba_vivo.py`, que cubren los 9 conjuntos, a través del servicio completo, es decir, validación, traducción a SoQL, consulta a datos.gov.co y conversión de la respuesta. Los dos escenarios se obtienen como se indica en la tabla siguiente.

| Escenario | Cómo se consigue |
|---|---|
| Sin caché | Cada ronda en frío usa una caché nueva y vacía, así que todas las consultas van al portal |
| Con caché | Las rondas en caliente reutilizan la caché de la última ronda en frío, así que ninguna va al portal |

La medición sigue además los criterios siguientes.

- El tiempo es el que devuelve el servicio en `extensions.ms`, que va desde que recibe la consulta hasta que devuelve la respuesta convertida.
- El percentil 90 se calcula por rango más cercano inferior con la expresión `ordenados[int(0.9 * (n - 1))]`.
- El script no toca la caché ni el registro de la capa (`~/.cache/tfm-graphql/` y `capa-graphql/logs/`), ya que las cachés y los registros de cada ronda se escriben en la carpeta de salida.

## Requisitos previos

La medición necesita Python 3.10 o superior, las dependencias de `../capa-graphql/requirements.txt`, conexión a internet y las credenciales de la API de datos.gov.co en `../spike-soda3/.env` o en las variables de entorno `SOCRATA_KEY_ID` y `SOCRATA_KEY_SECRET` (ver [`../spike-soda3/README.md`](../spike-soda3/README.md)). Como el escenario sin caché depende de la red y de la carga del portal, conviene ejecutarla desde una conexión estable y anotar la fecha y la hora.

## Uso

La medición se ejecuta con los siguientes comandos desde esta carpeta.

```bash
pip install -r ../capa-graphql/requirements.txt   # credenciales en ../spike-soda3/.env
python3 medir_latencia.py                         # 3 rondas en frío y 3 en caliente → resultados/AAAA-MM-DD/
python3 medir_latencia.py --rondas 5 --salida resultados/prueba
python3 medir_latencia.py --capa ../capa-graphql  # otra ubicación de la capa (por defecto, ../capa-graphql)
```

Al terminar, el script imprime una tabla en Markdown con la mediana, la media, el percentil 90, el mínimo y el máximo de cada escenario.

## Archivos de salida

Cada medición genera los archivos siguientes en la carpeta de salida.

| Archivo | Contenido |
|---|---|
| `resumen.json` | Fecha de inicio (UTC), rondas, ejecuciones correctas y estadísticas de cada escenario |
| `ejecuciones.json` | Una entrada por ejecución con la ronda, la consulta, si fue correcta, los milisegundos, el uso de la caché, las filas y el conjunto |
| `log_<ronda>.jsonl` | Registro del servicio en cada ronda, con consulta, SoQL, filas, tiempo total, tiempo de SODA y caché |
| `cache_frio<k>.sqlite` | Cachés de cada ronda en frío, que no se versionan (`*.sqlite` en `.gitignore`) |

## Resultados

La siguiente tabla resume la medición reportada en la memoria.

| Fecha | Ejecuciones | Sin caché, mediana / media / p90 / máx. (ms) | Con caché, mediana / máx. (ms) | Uso |
|---|---|---|---|---|
| 06/11/2026 (`resultados/2026-11-06/`) | 120/120 correctas | 279 / 524 / 703 / 4.591 | 1 / 10 | Tabla 13 del Borrador 2 |

La caché reduce la mediana de 279 ms a 1 ms, por lo que las consultas repetidas responden de forma prácticamente inmediata. La medición del 06/11/2026 se hizo con una versión previa de este script con la misma lógica (mismas consultas, rondas, cachés y estadísticas), y sus resultados se pasaron al formato actual. Además, el portal es muy variable, ya que en una prueba posterior de una ronda el máximo sin caché llegó a 7,2 s, por lo que para la memoria conviene citar siempre la mediana, el percentil 90 y la fecha de la medición.
