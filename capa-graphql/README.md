# Capa GraphQL sobre datos.gov.co

Capa de solo lectura que expone 9 conjuntos de datos.gov.co con un esquema GraphQL tipado y traduce cada consulta a SoQL, el lenguaje de consulta de la API SODA3, siguiendo las reglas de [`CONVENCIONES.md`](CONVENCIONES.md). La capa es la pieza central del repositorio, ya que el conjunto de datos, la evaluación y la medición de latencia ejecutan sus consultas a través de ella. Este documento describe primero los requisitos previos y la puesta en marcha del servidor, después las piezas que componen la capa y cómo regenerar los esquemas, y al final las pruebas disponibles.

## Conjuntos expuestos

La capa expone los siguientes conjuntos, cada uno con un campo raíz de filas (`<alias>`) y otro de agregados (`<alias>Aggregate`).

| Identificador | Alias GraphQL | Tema |
|---|---|---|
| `gcq5-hvdx` | `vacunacionAftosaVichada` | Vacunación contra la fiebre aftosa en el Vichada |
| `h2yr-zfb2` | `subsidiosVivienda` | Subsidios de vivienda asignados |
| `uejq-wxrr` | `evaluacionesAgricolas` | Evaluaciones agropecuarias municipales |
| `8yi9-t44c` | `traficoPeajes` | Tráfico vehicular en peajes de la ANI |
| `3ebi-d83g` | `energiaZonasNoInterconectadas` | Servicio de energía en zonas no interconectadas |
| `rtai-k9uh` | `indiceGobiernoDigital` | Índice de Gobierno Digital |
| `kekd-7v7h` | `calidadAire` | Calidad del aire, promedio anual |
| `nxt2-39c3` | `calidadAguaIrca` | Calidad del agua para consumo humano (IRCA) |
| `ni93-8mm5` | `preciosMinerales` | Precios base de minerales para la liquidación de regalías |

## Requisitos previos

La capa necesita Python 3.10 o superior, conexión a internet y una API Key de datos.gov.co (Key ID y Key Secret). Las credenciales se leen de `../spike-soda3/.env` o de las variables de entorno `SOCRATA_KEY_ID` y `SOCRATA_KEY_SECRET`, y la forma de obtenerlas se explica en [`../spike-soda3/README.md`](../spike-soda3/README.md). Las pruebas del generador y del traductor y el modo `--offline` del servidor funcionan sin credenciales.

## Instalación y puesta en marcha

El servidor se instala e inicia con los siguientes comandos desde esta carpeta.

```bash
python3 -m venv ../.venv && source ../.venv/bin/activate     # opcional, en Windows: ..\.venv\Scripts\activate
pip install -r requirements.txt
cp ../spike-soda3/.env.example ../spike-soda3/.env           # completar SOCRATA_KEY_ID y SOCRATA_KEY_SECRET
python3 servidor.py                                          # http://127.0.0.1:8000/graphql (GraphiQL en el navegador)
python3 servidor.py --puerto 8080 --host 0.0.0.0             # otro puerto, accesible desde la red local
python3 servidor.py --offline                                # solo responde desde la caché (respaldo para la demostración)
```

El servidor ofrece las rutas siguientes.

| Ruta | Uso |
|---|---|
| `POST /graphql` | Recibe `{"query": "..."}` y devuelve la respuesta GraphQL, que incluye en `extensions` el conjunto, la SoQL, las filas, el tiempo y si vino de caché |
| `GET /graphql` | GraphiQL, para explorar el esquema y probar consultas |
| `GET /conjuntos` | Conjuntos disponibles, con identificador, alias y descripción |
| `GET /esquema/{id o alias}` | SDL compacto del conjunto, es decir, el esquema que recibe el modelo en la instrucción |
| `GET /salud` | Estado del servidor |

Con el servidor en marcha, una consulta se puede lanzar desde la terminal de la forma siguiente.

```bash
curl -s http://127.0.0.1:8000/graphql -H 'Content-Type: application/json' \
  -d '{"query": "{ subsidiosViviendaAggregate(orderBy: [{count: DESC}], limit: 3) { programa count } }"}'
curl -s http://127.0.0.1:8000/esquema/subsidiosVivienda
```

La capa también se puede usar desde Python sin levantar el servidor, que es como la emplean `dataset/`, `evaluacion/` y `medicion-latencia/`.

```python
from servicio import Servicio
svc = Servicio()
svc.ejecutar('{ vacunacionAftosaVichadaAggregate { municipio count } }')
# {"data": {...}, "extensions": {"dataset": ..., "soql": ..., "ms": ..., "cache": ...}}
```

## Caché y registro

La caché de respuestas se guarda en `~/.cache/tfm-graphql/soda.sqlite`, fuera de la carpeta sincronizada, y su clave combina el conjunto, la SoQL y el tamaño de página. Su ubicación se cambia con la variable de entorno `SODA_CACHE`, y en modo `--offline` la capa solo responde con lo que ya está en caché, lo que permite repetir la validación del conjunto de datos y la evaluación sobre la misma instantánea del portal. Además, cada consulta se registra en `logs/consultas.jsonl`, que sirve para medir la latencia. Ni la caché ni el registro se versionan.

## Piezas

La siguiente tabla relaciona cada paso de la construcción con sus archivos.

| Paso | Archivo | Función |
|---|---|---|
| 2 | `perfilar_columnas.py` | Perfila las columnas (valores distintos, enteros, fechas con hora) y guarda el resultado en `perfiles/` |
| 3 | `esquema-gcq5-hvdx.graphql`, `ejemplos-gcq5-hvdx.jsonl`, `validar_ejemplos.py` | Esquema de referencia de `gcq5-hvdx` y 20 tripletas pregunta → GraphQL → SoQL que fijan la traducción esperada |
| 4 | `datasets.yaml`, `generador.py` | Registro de conjuntos (alias, exclusiones, roles, conversiones y fusiones de enums) y generación de esquemas en `esquemas/` |
| 5 | `traductor.py` | Traducción GraphQL → SoQL y conversión de la respuesta de SODA |
| 6 | `soda_cliente.py`, `servicio.py`, `servidor.py` | Cliente SODA3 con caché, ejecución completa de una consulta y servidor HTTP |

La carpeta `esquemas/` contiene, para cada conjunto, los archivos que se describen a continuación, todos generados por `generador.py`.

| Archivo | Contenido |
|---|---|
| `<id>.graphql` | Tipos y campos raíz del conjunto, con descripciones |
| `<id>.prompt.graphql` | Versión compacta que se incluye en la instrucción del modelo |
| `<id>.mapping.json` | Correspondencias entre nombres GraphQL y columnas SODA que usa el traductor |
| `comunes.graphql` | Tipos compartidos (escalares, filtros y `OrderDirection`) |
| `schema.graphql` | Esquema completo, con los tipos comunes y todos los conjuntos |
| `revision-enums.md` | Valores de enum fusionados automáticamente y pares parecidos que conviene revisar |

Las carpetas `metadata/` y `perfiles/` guardan los metadatos del portal y los perfiles de columnas, que quedan congelados, de modo que el generador no consulta el portal.

## Regenerar los esquemas

Tras cambiar `datasets.yaml`, los esquemas se regeneran sin red con el generador, mientras que añadir un conjunto nuevo exige además descargar sus metadatos y perfilar sus columnas.

```bash
python3 generador.py                     # todos los conjuntos del registro
python3 generador.py h2yr-zfb2           # solo un conjunto
python3 perfilar_columnas.py <id>        # conjunto nuevo, con credenciales → perfiles/<id>.json
```

Para fusionar dos valores de enum que el generador marca en `revision-enums.md`, se añaden en `valueAliases` de `datasets.yaml` y se vuelve a ejecutar el generador. Cualquier cambio en el traductor puede alterar la SoQL de los pares del conjunto de datos, por lo que después conviene ejecutar `python3 construir.py revalidar` en `../dataset/`.

## Pruebas

Las pruebas disponibles se ejecutan con los comandos siguientes, y las dos primeras no necesitan red.

```bash
python3 test_generador.py           # generación de los 9 esquemas (sin red)
python3 test_traductor.py           # traductor, las 20 tripletas coinciden carácter a carácter (sin red)
python3 test_servidor.py            # servicio, rutas HTTP, caché y modo sin conexión, con un cliente SODA simulado
python3 test_servidor.py --vivo     # añade una prueba contra el portal real (requiere credenciales)
python3 prueba_vivo.py              # 20 consultas de extremo a extremo sobre los 9 conjuntos (requiere credenciales)
python3 validar_ejemplos.py gcq5-hvdx   # valida las tripletas de referencia → ejemplos-gcq5-hvdx.resultados.json
```

Las pruebas también se pueden ejecutar con `pytest` (`python3 -m pytest -q`) si está instalado.
