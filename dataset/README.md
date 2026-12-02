# Conjunto de datos Texto→GraphQL (OE3)

Pares de pregunta en español y consulta GraphQL sobre los 9 conjuntos de datos.gov.co que expone `capa-graphql`. Todas las consultas se validaron contra el esquema y se ejecutaron en el portal real. Versión del 29/11/2026, tras la revisión humana.

## Archivos

La carpeta contiene los siguientes archivos:

| Archivo | Contenido |
|---|---|
| `train.jsonl`, `val.jsonl`, `test.jsonl` | Particiones de 8 conjuntos (objetivo 70/15/15, resultado 68.0/15.3/16.6) |
| `reservado.jsonl` | `ni93-8mm5` completo, como prueba secundaria con un esquema no visto |
| `preguntas_verificadas.csv` | Las 1.361 preguntas tras la revisión humana (29/11/2026), con la consulta y la respuesta guardada. Es la fuente de las preguntas; la SoQL de esta tabla es anterior a la corrección de los enums fusionados y la válida es la de las particiones |
| `ejecutar_revision.py` | Ejecuta las consultas de `preguntas_verificadas.csv` (en vivo o con las respuestas guardadas) para cotejarlas con la pregunta |
| `lexico.py` | Vocabulario en español de cada conjunto, con nombres de filas, campos, medidas y forma de filtrar |
| `construir.py` | Generación, validación y partición (ver "Reproducir") |
| `trabajo/valores.json` | Valores reales consultados en el portal, como años, valores frecuentes y medias |
| `trabajo/candidatos.jsonl` | Todos los candidatos generados |
| `trabajo/validados.jsonl` | Resultado de validar cada candidato, con SoQL, filas, primeras filas de la respuesta y motivo de rechazo |
| `trabajo/estadisticas.json` | Recuentos por conjunto, partición y categoría |

Cada línea de las particiones contiene:

```json
{"id": "train-0434", "dataset": "h2yr-zfb2", "categoria": "suma+filtro",
 "pregunta": "Total de hogares beneficiados en Nariño.",
 "graphql": "{ subsidiosViviendaAggregate(where: {departamento: {eq: NARINO}}) { sum { hogares } } }",
 "soql": "SELECT sum(hogares) AS sum_hogares WHERE departamento = 'NARIÑO' LIMIT 100",
 "filas": 1, "origen": "plantilla", "revision": "verificada"}
```

## Cifras

La siguiente tabla muestra los pares por conjunto y partición:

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

Sobre estos pares se destacan los siguientes puntos:

- 1.397 candidatos, de los que 1.361 son válidos (97.4%). No hubo errores de esquema ni de SoQL. Los 36 rechazos devolvieron resultados vacíos, en concreto 28 sumas nulas o cero, 5 conteos 0 y 3 promedios nulos.
- 28 categorías de consulta, más 6 exclusivas de las 20 tripletas originales. Abarcan conteos, sumas, promedios, mínimos y máximos, agrupaciones simples y dobles, top-N, filtros `in`, `neq`, `contains` y `startsWith`, rangos de años y fechas, `_or`, paginación, conteo distinto y evolución anual.
- 1.142 consultas de agregación y 219 de filas. Media de 14,7 palabras por pregunta (13,4 antes de nombrar las columnas de las consultas de filas, 26/11/2026).
- Incluye las 20 tripletas validadas de `gcq5-hvdx` (`origen: "ejemplo"`).

## Método

El conjunto se construye en cuatro fases:

1. **Valores reales (`explorar`):** para cada conjunto se consultan, a través de la capa, los siguientes datos:
   - Los años disponibles.
   - Los 30 valores más frecuentes de cada campo de filtro.
   - La media y el máximo de cada medida.
   - Los meses con datos.

   De este modo, las preguntas usan valores que existen en el portal.
2. **Plantillas (`generar`):** la generación sigue estas reglas:
   - 28 plantillas, cada una con varias redacciones en español, se instancian con el léxico de `lexico.py` y con esos valores (semilla fija 20261101).
   - La consulta se escribe directamente en la forma canónica de `CONVENCIONES.md` §9.
   - Cada consulta GraphQL aparece una sola vez en el conjunto.
3. **Validación (`validar`):** cada candidato pasa por estos controles:
   - `graphql.validate` contra el esquema de la capa.
   - Ejecución completa en datos.gov.co (traducción, SODA3 y conversión).
   - Se descartan las consultas cuya respuesta no aporta información (conteo 0, suma o promedio nulos, sin filas).
4. **Partición (`particionar`):** la división cumple estas condiciones:
   - Estratificada por conjunto y categoría, con objetivo 70/15/15, aunque el redondeo y el mínimo por categoría dejan un 68.0% en *train*, un 15.3% en *val* y un 16.6% en *test* (sobre 1.245 pares).
   - Como cada consulta es única, ninguna pregunta de prueba es una paráfrasis de una de entrenamiento.
   - `ni93-8mm5` queda fuera del entrenamiento.

## Reproducir

El conjunto se regenera con los siguientes comandos:

```bash
pip install -r ../capa-graphql/requirements.txt     # credenciales en ../spike-soda3/.env
python3 construir.py explorar
python3 construir.py generar
python3 construir.py validar       # reanudable; con la caché de la capa no vuelve a consultar el portal
python3 construir.py revalidar     # tras un cambio del traductor: revalida los pares cuya SoQL cambia
python3 construir.py particionar   # aplica con_columnas y, si existe preguntas_verificadas.csv, conserva sus preguntas
python3 construir.py columnas      # aplica con_columnas a las particiones sin volver a particionar (salta las verificadas)
python3 construir.py verificadas   # copia a las particiones las preguntas de preguntas_verificadas.csv
```

## Columnas en las consultas de filas (26/11/2026)

Las 219 consultas de filas devuelven unas columnas que elige la plantilla (campo `mostrar` de `lexico.py`), pero la pregunta no las nombraba ("Lista 5 precios base de minerales expresados en Lb."). En el piloto de CodeLlama, 18 de los 52 fallos del conjunto reservado y 7 de los 18 del test tenían el filtro correcto y solo cambiaban las columnas: el modelo solo las acierta si memorizó la plantilla. Desde el 26/11/2026, `con_columnas` añade a la pregunta las columnas de la referencia, con las frases de `lexico.py` (campo `etiquetas` para los que no son dimensiones, medidas ni fechas):

- Afirmativas: "Lista 5 precios base de minerales expresados en Lb: mineral, precio base, fecha de inicio de vigencia y fecha de fin de vigencia."
- Interrogativas: "¿Cuáles son los 10 precios base de minerales con mayor precio base? Indica mineral, unidad, fecha de inicio de vigencia y precio base."

Cambian 216 preguntas (130 *train*, 28 *val*, 33 *test* y 25 reservado). Las 3 tripletas originales de filas que ya nombraban las columnas se dejan igual. Los ids, las consultas, la SoQL y las particiones no cambian. En la revisión humana, la lista de columnas puede redactarse de forma más natural siempre que nombre las mismas columnas.

## Revisión humana (29/11/2026)

Los dos integrantes del equipo revisaron las 1.361 preguntas, cada uno la mitad, y corrigieron las que sonaban poco naturales sin tocar la consulta GraphQL. El resultado está en `preguntas_verificadas.csv`, y `python3 construir.py verificadas` lo copia a las particiones:

- **Cambios:** 48 preguntas (33 *train*, 11 *val*, 3 *test* y 1 reservado). Casi todos añaden el artículo ("¿Cuánto suma la energía reactiva…?", "¿Cuánto suman los hogares beneficiados…?"), ajustan la conjunción ("sector e índice") o reformulan los "Top 5" y "¿Qué 5…?". Antes de aplicarlas se corrigieron tres erratas de la revisión (tildes y un signo sobrante) y se dejó igual la pregunta de `val-0003`.
- **Comprobaciones:** `verificadas` falla si el id, la partición, el conjunto, la categoría o la consulta de una fila no coinciden con las particiones. Ejecutarla dos veces no cambia nada, y `particionar` regenera exactamente las mismas cuatro particiones, con las preguntas verificadas.
- **Marca:** todos los pares tienen `"revision": "verificada"`. `columnas` ya no los modifica.
- **Ejecución en vivo (29/11/2026):** las 1.361 consultas devuelven datos (ninguna vacía ni con error) y la SoQL coincide con la de las particiones. En 8 pares cambia el número de filas porque el portal se actualizó: 6 evoluciones anuales del IRCA de `nxt2-39c3`, que tienen un año más, y 2 agrupaciones de `h2yr-zfb2`. La evaluación usa la instantánea de la caché de la capa, no el portal vivo.

## Limitaciones y pendientes

Quedan por considerar los siguientes aspectos:

- **Uso de un LLM.** Las redacciones de las plantillas se escribieron con ayuda de un LLM (Claude) y después se revisaron a mano (sección anterior). Este uso debe declararse en la memoria.
- **Una redacción por consulta.** No hay paráfrasis múltiples de la misma consulta. Si hace falta más variedad lingüística, se pueden añadir paráfrasis de las preguntas de entrenamiento, dejando val y test intactos.
- **Agrupación por enum fusionado.** Al agrupar o contar valores distintos sobre una columna `enum` con variantes fusionadas (por ejemplo `diaDeDemandaMaxima`), la capa devolvía una fila por variante original (`SABADO` tres veces) y contaba las variantes. `traductor.py` agrupa y cuenta ahora por una expresión `case(...)` que reduce cada grupo a su primera variante. `python3 construir.py revalidar` volvió a ejecutar los 129 pares válidos cuya SoQL cambiaba (todos siguen siendo válidos) y `particionar` regeneró las particiones. Los ids, las preguntas y las consultas GraphQL no cambian, mientras que dentro del conjunto final cambian la SoQL de 83 pares (56 *train*, 14 *val* y 13 *test*) y el número de filas de 38. Los otros 46 pares revalidados no forman parte de las particiones.
- **`rtai-k9uh`.** No se generan preguntas de evolución anual del puntaje, porque los puntajes de 2021 y 2025 no son comparables.
- **`gcq5-hvdx`.** Solo tiene la vigencia 2024, así que sus preguntas temporales son poco variadas.
- **Datos vivos.** Las respuestas corresponden al portal el 01/11/2026, salvo las de los pares revalidados el 06/11/2026, y la caché de la capa (`~/.cache/tfm-graphql/soda.sqlite`) conserva esa instantánea para la evaluación.
