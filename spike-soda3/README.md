# Prueba de la API SODA3 y selección de conjuntos

Esta carpeta recoge la exploración inicial del portal datos.gov.co, realizada el 01/11/2026, que corresponde a los pasos 1 y 2 de la construcción de la capa GraphQL. Primero se probó la API SODA3 sobre el conjunto `gcq5-hvdx` para conocer la autenticación, la forma de la respuesta, la paginación y los errores, y después se filtró el catálogo del portal para elegir los conjuntos que expone la capa. Además, la carpeta contiene la plantilla de credenciales que usan todos los módulos del repositorio. Este documento describe los archivos, los requisitos previos, los comandos y las decisiones que se derivaron de la prueba.

## Archivos

La carpeta contiene los siguientes archivos.

| Archivo o carpeta | Contenido |
|---|---|
| `.env.example` | Plantilla de credenciales, que se copia como `.env` y que leen la capa, el conjunto de datos, la evaluación y la medición de latencia |
| `soda3_probe.py` | Prueba de la API (paso 1), que descarga los metadatos, lanza consultas SoQL de prueba y escribe un informe en Markdown. Además, define `load_env`, `load_token` y `soql`, que reutilizan otros scripts |
| `filtrar_catalogo.py` | Filtro del catálogo (paso 2) según licencia, ausencia de datos personales, categoría y tipos de columna |
| `perfilar.py` | Perfil de los candidatos, con número de filas, rango temporal y muestra |
| `HALLAZGOS.md` | Conclusiones de la prueba de SODA3 y decisiones tomadas |
| `CANDIDATOS.md` | Criterios del filtro y tabla de los 20 candidatos perfilados con su valoración |
| `out/informe-gcq5-hvdx.md`, `out/resultados-gcq5-hvdx.json` | Informe y resultados de la prueba sobre `gcq5-hvdx` |
| `out/metadata/`, `out/catalogo/metadata/` | Metadatos de `/api/views/{id}.json` de cada conjunto probado o perfilado |
| `out/catalogo/catalogo.json`, `filtrados.json`, `perfiles.json` | Catálogo descargado, candidatos que superan el filtro y perfiles |

## Requisitos previos

Los scripts necesitan Python 3.10 o superior y la biblioteca `requests`, que ya está incluida en `../capa-graphql/requirements.txt`. Las consultas exigen una API Key de datos.gov.co, que se crea en el perfil de usuario del portal (sección *Developer Settings*) y que consta de un Key ID y un Key Secret. Los metadatos, en cambio, son públicos y no requieren autenticación.

## Configuración de credenciales

Las credenciales se configuran copiando la plantilla y completando los dos valores de la API Key.

```bash
cp .env.example .env
# Editar .env y completar SOCRATA_KEY_ID y SOCRATA_KEY_SECRET
```

Las variables de entorno con el mismo nombre tienen prioridad sobre el archivo, lo que permite usar el repositorio sin crear `.env`. La variable `SOCRATA_APP_TOKEN` se mantiene como alternativa, aunque en la prueba del 01/11/2026 devolvió `403 permission_denied`. El archivo `.env` está excluido en `.gitignore`, de modo que las credenciales nunca se versionan.

## Uso

Los scripts se ejecutan desde esta carpeta con los siguientes comandos.

```bash
pip install -r ../capa-graphql/requirements.txt
python3 soda3_probe.py gcq5-hvdx                    # prueba de la API → out/informe-gcq5-hvdx.md
python3 soda3_probe.py gcq5-hvdx h2yr-zfb2 --out out # varios conjuntos y carpeta de salida
python3 filtrar_catalogo.py                         # lee out/catalogo/catalogo.json → out/catalogo/filtrados.json
python3 perfilar.py h2yr-zfb2 uejq-wxrr             # perfila candidatos → out/catalogo/
```

El catálogo `out/catalogo/catalogo.json` se descargó de la Discovery API de Socrata (`api.us.socrata.com/api/catalog/v1`, dominio www.datos.gov.co) con los 3.000 conjuntos más vistos de los 8.467 disponibles, y `filtrar_catalogo.py` trabaja sobre esa copia sin conexión.

## Resultados y decisiones

La prueba y el filtro dieron lugar a las siguientes decisiones, que se desarrollan en `HALLAZGOS.md` y `CANDIDATOS.md`.

- Las consultas se hacen por POST a `/api/v3/views/{id}/query.json` con autenticación básica mediante la API Key, ya que sin credenciales el portal responde `403 authentication_required`.
- Todos los valores llegan como cadenas, incluidos números y conteos, por lo que la capa convierte cada valor según el tipo declarado en el esquema.
- La latencia observada osciló entre 490 y 1.540 ms por consulta, con una mediana cercana a 600 ms, lo que justificó añadir una caché de respuestas a la capa.
- Sin `ORDER BY` el orden de las páginas no está garantizado, de modo que la capa añade `ORDER BY :id` cuando pagina.
- La columna `predio` de `gcq5-hvdx` se excluye del esquema porque, junto con las coordenadas, podría identificar a particulares.
- De los 150 candidatos que superaron el filtro se perfilaron 22 y se eligieron 8 que, junto con `gcq5-hvdx`, forman los 9 conjuntos de la capa (`gcq5-hvdx`, `h2yr-zfb2`, `uejq-wxrr`, `8yi9-t44c`, `3ebi-d83g`, `rtai-k9uh`, `kekd-7v7h`, `nxt2-39c3` y `ni93-8mm5`).
