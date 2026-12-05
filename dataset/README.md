# Conjunto de datos Texto→GraphQL (OE3)

Pares de pregunta en español y consulta GraphQL sobre los 9 conjuntos de datos.gov.co que expone `capa-graphql`. Todas las consultas se validaron contra el esquema y se ejecutaron en el portal real, y esta es la versión del 29/11/2026, posterior a la revisión humana. Este documento describe los archivos y su formato, las cifras del conjunto, el método de construcción, los requisitos y comandos para reproducirlo y, al final, los cambios posteriores y las limitaciones.

## Archivos

La carpeta contiene los siguientes archivos.

| Archivo | Contenido |
|---|---|
| `train.jsonl`, `val.jsonl`, `test.jsonl` | Particiones de 8 conjuntos (objetivo 70/15/15, resultado 68,0/15,3/16,6) |
| `reservado.jsonl` | `ni93-8mm5` completo, como prueba secundaria con un esquema no visto |
| `preguntas_verificadas.csv` | Las 1.361 preguntas tras la revisión humana (29/11/2026), con la consulta y la respuesta guardada. Es la fuente de las preguntas, aunque su SoQL es anterior a la corrección de los enums fusionados y la válida es la de las particiones |
| `construir.py` | Generación, validación y partición del conjunto (ver la sección "Reproducir") |
| `ejecutar_revision.py` | Ejecuta las consultas de `preguntas_verificadas.csv`, en vivo o con las respuestas guardadas, para cotejarlas con la pregunta |
| `lexico.py` | Vocabulario en español de cada conjunto, con nombres de filas, campos, medidas y forma de filtrar |
| `trabajo/valores.json` | Valores reales consultados en el portal, como años, valores frecuentes y medias |
| `trabajo/candidatos.jsonl` | Todos los candidatos generados |
| `trabajo/validados.jsonl` | Resultado de validar cada candidato, con SoQL, filas, primeras filas de la respuesta y motivo de rechazo |
| `trabajo/estadisticas.json` | Recuentos por conjunto, partición y categoría |

Cada línea de las particiones es un objeto JSON con la forma del ejemplo siguiente, en el que `origen` indica si el par procede de una plantilla o de las tripletas originales y `revision` marca los pares revisados a mano.

```json
{"id": "train-0434", "dataset": "h2yr-zfb2", "categoria": "suma+filtro",
 "pregunta": "Total de hogares beneficiados en Nariño.",
 "graphql": "{ subsidiosViviendaAggregate(where: {departamento: {eq: NARINO}}) { sum { hogares } } }",
 "soql": "SELECT sum(hogares) AS sum_hogares WHERE departamento = 'NARIÑO' LIMIT 100",
 "filas": 1, "origen": "plantilla", "revision": "verificada"}
```

## Cifras

La siguiente tabla muestra el número de pares por conjunto y partición.

| Conjunto | train | val | test | reservado | Total |
|---|---|---|---|---|---|
| `gcq5-hvdx` | 119 | 22 | 25 | — | 166 |
| `h2yr-zfb2` | 115 | 27 | 28 | — | 170 |
| `uejq-wxrr` | 118 | 28 | 30 | — | 176 |
| `8yi9-t44c` | 114 | 23 | 25 | — | 162 |
| `3ebi-d83g` | 117 | 28 | 29 | — | 174 |
| `rtai-k9uh` | 70 | 19 | 20 | — | 109 |
| `kekd-7v7h` | 106 | 24 | 26 | — | 156 |
| `nxt2-39c3` | 88 | 20 | 24 | — | 132 |
| `ni93-8mm5` | — | — | — | 116 | 116 |
| **Total** | **847** | **191** | **207** | **116** | **1.361** |

Sobre estos pares se destacan los siguientes puntos.

- Se generaron 1.397 candidatos, de los que 1.361 son válidos (97,4 %). No hubo errores de esquema ni de SoQL, y los 36 rechazos devolvieron resultados vacíos, en concreto 28 sumas nulas o cero, 5 conteos 0 y 3 promedios nulos.
- Las consultas se reparten en 28 categorías, más 6 exclusivas de las 20 tripletas originales, que abarcan conteos, sumas, promedios, mínimos y máximos, agrupaciones simples y dobles, top-N, filtros `in`, `neq`, `contains` y `startsWith`, rangos de años y fechas, `_or`, paginación, conteo distinto y evolución anual.
- Hay 1.142 consultas de agregación y 219 de filas, con una media de 14,7 palabras por pregunta (13,4 antes de nombrar las columnas de las consultas de filas, el 26/11/2026).
- El conjunto incluye las 20 tripletas validadas de `gcq5-hvdx`, marcadas con `origen: "ejemplo"`.

## Método

El conjunto se construye en cuatro fases, que se ejecutan en orden.

1. **Valores reales (`explorar`).** Para cada conjunto se consultan a través de la capa los años disponibles, los 30 valores más frecuentes de cada campo de filtro, la media y el máximo de cada medida y los meses con datos, de modo que las preguntas usan valores que existen en el portal.
2. **Plantillas (`generar`).** Las 28 plantillas, cada una con varias redacciones en español, se instancian con el léxico de `lexico.py` y con esos valores (semilla fija 20261101). La consulta se escribe directamente en la forma canónica del apartado 9 de `CONVENCIONES.md`, y cada consulta GraphQL aparece una sola vez en el conjunto.
3. **Validación (`validar`).** Cada candidato se valida con `graphql.validate` contra el esquema de la capa y se ejecuta completo en datos.gov.co (traducción, SODA3 y conversión). Después se descartan las consultas cuya respuesta no aporta información, como un conteo 0, una suma o un promedio nulos o una consulta sin filas.
4. **Partición (`particionar`).** La división se estratifica por conjunto y categoría con un objetivo de 70/15/15, aunque el redondeo y el mínimo por categoría dejan un 68,0 % en *train*, un 15,3 % en *val* y un 16,6 % en *test* (sobre 1.245 pares). Como cada consulta es única, ninguna pregunta de prueba es una paráfrasis de una de entrenamiento, y `ni93-8mm5` queda fuera del entrenamiento.

## Requisitos previos

La construcción usa la capa GraphQL como biblioteca, por lo que necesita Python 3.10 o superior, las dependencias de `../capa-graphql/requirements.txt` y, para las fases que consultan el portal, las credenciales de `../spike-soda3/.env` (ver [`../spike-soda3/README.md`](../spike-soda3/README.md)). Las particiones ya están versionadas, así que para usarlas en el ajuste o la evaluación no hace falta ejecutar nada.

## Reproducir

El conjunto se regenera con los siguientes comandos desde esta carpeta.

```bash
pip install -r ../capa-graphql/requirements.txt     # credenciales en ../spike-soda3/.env
python3 construir.py explorar      # valores reales → trabajo/valores.json
python3 construir.py generar       # plantillas → trabajo/candidatos.jsonl
python3 construir.py validar       # reanudable, y con la caché de la capa no vuelve a consultar el portal → trabajo/validados.jsonl
python3 construir.py revalidar     # tras un cambio del traductor, revalida los pares cuya SoQL cambia
python3 construir.py particionar   # aplica con_columnas y, si existe preguntas_verificadas.csv, conserva sus preguntas
python3 construir.py columnas      # aplica con_columnas a las particiones sin volver a particionar (salta las verificadas)
python3 construir.py verificadas   # copia a las particiones las preguntas de preguntas_verificadas.csv
```

## Revisar las consultas

El script `ejecutar_revision.py` ejecuta las consultas de `preguntas_verificadas.csv` y guarda la SoQL y las primeras filas de cada respuesta, lo que permite comprobar que cada pregunta corresponde a su consulta. Toma del CSV solo el identificador y lee la pregunta y la consulta de las particiones, que son la fuente fiable. Se usa con los comandos siguientes.

```bash
python3 ejecutar_revision.py --guardadas                 # sin red, con las respuestas de trabajo/validados.jsonl
python3 ejecutar_revision.py                             # en vivo contra datos.gov.co (requiere credenciales)
python3 ejecutar_revision.py --offline                   # con la capa, pero solo desde la caché local
python3 ejecutar_revision.py --ids train-0001 test-0042  # solo esos identificadores
python3 ejecutar_revision.py --dataset 3ebi-d83g --filas 10
```

La salida es `revision_resultados.csv`, con separador `;` y codificación UTF-8 con BOM, de modo que se abre directamente en Excel.

## Columnas en las consultas de filas (26/11/2026)

Las 219 consultas de filas devuelven unas columnas que elige la plantilla (campo `mostrar` de `lexico.py`), pero la pregunta no las nombraba, como en "Lista 5 precios base de minerales expresados en Lb.". En el piloto de CodeLlama, 18 de los 52 fallos del conjunto reservado y 7 de los 18 de *test* tenían el filtro correcto y solo cambiaban las columnas, lo que indica que el modelo solo las acierta si memorizó la plantilla. Por ello, desde el 26/11/2026 la función `con_columnas` añade a la pregunta las columnas de la referencia, con las frases de `lexico.py` (campo `etiquetas` para los que no son dimensiones, medidas ni fechas). Los ejemplos siguientes muestran el resultado.

- En las preguntas afirmativas, "Lista 5 precios base de minerales expresados en Lb: mineral, precio base, fecha de inicio de vigencia y fecha de fin de vigencia."
- En las interrogativas, "¿Cuáles son los 10 precios base de minerales con mayor precio base? Indica mineral, unidad, fecha de inicio de vigencia y precio base."

Cambian 216 preguntas (130 de *train*, 28 de *val*, 33 de *test* y 25 del reservado). Las 3 tripletas originales de filas que ya nombraban las columnas se dejan igual, y los identificadores, las consultas, la SoQL y las particiones no cambian. En la revisión humana, la lista de columnas podía redactarse de forma más natural siempre que nombrara las mismas columnas.

## Revisión humana (29/11/2026)

Los dos integrantes del equipo revisaron las 1.361 preguntas, cada uno la mitad, y corrigieron las que sonaban poco naturales sin tocar la consulta GraphQL. El resultado está en `preguntas_verificadas.csv`, y `python3 construir.py verificadas` lo copia a las particiones. La revisión se resume en los puntos siguientes.

- Cambiaron 48 preguntas (33 de *train*, 11 de *val*, 3 de *test* y 1 del reservado). Casi todos los cambios añaden el artículo ("¿Cuánto suma la energía reactiva…?", "¿Cuánto suman los hogares beneficiados…?"), ajustan la conjunción ("sector e índice") o reformulan los "Top 5" y "¿Qué 5…?". Antes de aplicarlas se corrigieron tres erratas de la revisión (tildes y un signo sobrante) y se dejó igual la pregunta de `val-0003`.
- La orden `verificadas` falla si el identificador, la partición, el conjunto, la categoría o la consulta de una fila no coinciden con las particiones. Ejecutarla dos veces no cambia nada, y `particionar` regenera exactamente las mismas cuatro particiones con las preguntas verificadas.
- Todos los pares tienen la marca `"revision": "verificada"`, por lo que `columnas` ya no los modifica.
- En la ejecución en vivo del 29/11/2026, las 1.361 consultas devolvieron datos, ninguna vacía ni con error, y la SoQL coincidió con la de las particiones. En 8 pares cambió el número de filas porque el portal se actualizó, en concreto 6 evoluciones anuales del IRCA de `nxt2-39c3`, que tienen un año más, y 2 agrupaciones de `h2yr-zfb2`. Por este motivo, la evaluación usa la instantánea de la caché de la capa y no el portal vivo.

## Limitaciones y pendientes

Quedan por considerar los siguientes aspectos.

- Las redacciones de las plantillas se escribieron con ayuda de un LLM (Claude) y después se revisaron a mano, como se describe en la sección anterior. Este uso debe declararse en la memoria.
- Cada consulta tiene una sola redacción, sin paráfrasis múltiples. Si hiciera falta más variedad lingüística, se podrían añadir paráfrasis de las preguntas de entrenamiento dejando *val* y *test* intactos.
- Al agrupar o contar valores distintos sobre una columna `enum` con variantes fusionadas (por ejemplo `diaDeDemandaMaxima`), la capa devolvía una fila por variante original (`SABADO` tres veces) y contaba las variantes. Ahora `traductor.py` agrupa y cuenta por una expresión `case(...)` que reduce cada grupo a su primera variante. La orden `python3 construir.py revalidar` volvió a ejecutar los 129 pares válidos cuya SoQL cambiaba, que siguen siendo válidos, y `particionar` regeneró las particiones. Los identificadores, las preguntas y las consultas GraphQL no cambian, mientras que dentro del conjunto final cambian la SoQL de 83 pares (56 de *train*, 14 de *val* y 13 de *test*) y el número de filas de 38. Los otros 46 pares revalidados no forman parte de las particiones.
- En `rtai-k9uh` no se generan preguntas de evolución anual del puntaje, porque los puntajes de 2021 y 2025 no son comparables.
- `gcq5-hvdx` solo tiene la vigencia 2024, así que sus preguntas temporales son poco variadas.
- Las respuestas corresponden al portal el 01/11/2026, salvo las de los pares revalidados el 06/11/2026, y la caché de la capa (`~/.cache/tfm-graphql/soda.sqlite`) conserva esa instantánea para la evaluación.
