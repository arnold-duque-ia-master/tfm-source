# Evaluación técnica (OE4)

Esta carpeta contiene la línea base, la instrucción en español, las métricas técnicas, el análisis de errores y la prueba de McNemar del capítulo 6. Qwen2.5-Coder-7B y CodeLlama-7B se evalúan **solo ajustados con QLoRA**, entre sí y frente a **Granite-8B-Code-Instruct sin ajustar** con un ejemplo en contexto, según la decisión del 08/11/2026 (`tfm-internal`, sección 4.3). Este documento describe primero los archivos y los requisitos previos, después la instrucción, la línea base, el formato de predicciones y las métricas, y al final los resultados obtenidos y la comparación estadística.

## Archivos

La carpeta se organiza de la forma siguiente.

| Archivo o carpeta | Uso |
|---|---|
| `instruccion.py` | Plantilla de instrucción en español, común al ajuste QLoRA y a la línea base, y extracción de la consulta de la respuesta |
| `linea_base_granite.py` | Línea base con Granite-8B-Code-Instruct sin entrenamiento y con un ejemplo en contexto |
| `evaluar.py` | Métricas técnicas de cualquier archivo de predicciones, ya sea de la línea base o de los modelos ajustados |
| `mcnemar.py` | Prueba de McNemar exacta entre dos resultados de `evaluar.py` |
| `analizar_errores.py` | Clasificación de los fallos por tipo y exactitud por conjunto y por categoría |
| `lanzar_granite.bat`, `lanzar_evaluar.bat` | Lanzadores para Windows de la línea base y de la evaluación, que escriben `granite.log` y `evaluar.log` |
| `predicciones/<modelo>/<particion>.jsonl` y `.meta.json` | Predicciones en el formato común y metadatos de la ejecución |
| `resultados/<modelo>/<particion>.jsonl` y `.resumen.json` | Evaluación por par y resumen (total, por conjunto y por categoría) |
| `resultados/analisis_errores.md` y `.json` | Salida de `analizar_errores.py` |
| `descartado/linea-base-embeddings/` | Experimento descartado de recuperación por vecino más cercano con Qwen3-Embedding-0.6B-GraphQL (ver su README) |

Las carpetas de modelo son `granite-8b`, `codellama-qlora` y `qwen-qlora`.

## Requisitos previos

Los requisitos dependen de la parte que se quiera ejecutar, como se resume en la tabla siguiente.

| Tarea | Requisitos |
|---|---|
| `mcnemar.py`, `analizar_errores.py` | Python 3.10 o superior, sin dependencias externas, sin red ni GPU |
| `evaluar.py` | Dependencias de `../capa-graphql/requirements.txt` y credenciales en `../spike-soda3/.env`, o la caché de la capa si se usa `--offline` |
| `linea_base_granite.py` | Lo anterior más torch, transformers y bitsandbytes, con una GPU NVIDIA de 8 GB o más para la versión en 4 bits, o un Mac con unos 16 GB de memoria unificada para la versión en bf16 |

Las dependencias se instalan con el comando siguiente, que incluye las de la capa.

```bash
pip install -r requirements.txt
```

En Windows, PyTorch debe instalarse antes desde el índice de CUDA, como se explica en [`../ajuste/README.md`](../ajuste/README.md).

## Instrucción en español (`instruccion.py`)

El entrenamiento es completamente en español, al igual que la instrucción, las preguntas y los nombres de campos y valores del esquema, mientras que la sintaxis de GraphQL y los operadores de la capa (`eq`, `in`, `count`, `sum`, `orderBy`, `where`, `ASC`/`DESC`…) conservan la forma de `CONVENCIONES.md`. La instrucción tiene los elementos siguientes.

- El mensaje de sistema es el texto de `SISTEMA`, que pide traducir a GraphQL, responder solo con la consulta en una línea, usar solo el esquema y no emplear alias, variables ni fragmentos.
- El mensaje de usuario contiene `Esquema:` con el esquema compacto del conjunto (`capa-graphql/esquemas/<id>.prompt.graphql`) seguido de `Pregunta: …`. En la línea base, entre el esquema y la pregunta va el bloque `Ejemplo:` con una pregunta y su `Consulta:`, de modo que el esquema aparece una sola vez.
- En el ajuste QLoRA, `ejemplo_entrenamiento(par)` devuelve la conversación de un par con la consulta como respuesta del asistente. Cada modelo la convierte en texto con su plantilla de chat (`tokenizer.apply_chat_template`), así que la misma instrucción sirve para Qwen2.5-Coder, CodeLlama y Granite.

## Línea base con Granite-8B-Code-Instruct

La línea base es [`ibm-granite/granite-8b-code-instruct-4k`](https://huggingface.co/ibm-granite/granite-8b-code-instruct-4k) (Mishra et al., 2024), con licencia Apache 2.0 y sin ningún entrenamiento adicional, que en el banco de pruebas de referencia obtuvo un 7,65 % sin ejemplos y un 23,9 % con un ejemplo (Kesarwani et al., 2024). Su configuración tiene las características siguientes.

- El ejemplo en contexto es un par de `train.jsonl` del mismo conjunto de datos, elegido con la semilla `20261108` y común a todas sus preguntas, y sus identificadores quedan en `<particion>.meta.json`. Si la instrucción no cupiera en la ventana, se usaría el par más corto del conjunto.
- Como el modelo no está ajustado, la instrucción incluye además los tipos compartidos (`StringFilter`, `IntFilter`, `OrderDirection`…) que el esquema compacto omite, porque los modelos ajustados los aprenden en el entrenamiento. La opción `--sin-comunes` los quita.
- La decodificación es voraz, con hasta 256 *tokens* (`--max-nuevos`), y la consulta se extrae con `extraer_consulta`, que quita bloques de código y texto alrededor.
- Solo se evalúa `test.jsonl` (o `val.jsonl`), ya que `ni93-8mm5` no tiene pares de entrenamiento de los que tomar el ejemplo.

La línea base se ejecuta con los siguientes comandos desde esta carpeta.

```bash
python3 linea_base_granite.py --tokens                 # mide las instrucciones (solo el tokenizador, sin GPU)
python3 linea_base_granite.py --limite 10              # prueba rápida en el desktop (CUDA, 4 bits)
python3 linea_base_granite.py                          # test completo → predicciones/granite-8b/test.jsonl
python3 linea_base_granite.py --revision b996987fb31d62d4cb4a19adad1f06ee8a3d6109   # revisión usada en el TFM
python3 linea_base_granite.py --cuantizacion ninguna --dispositivo mps   # MacBook (bf16, unos 16 GB)
python3 evaluar.py predicciones/granite-8b/test.jsonl
```

En Windows, `lanzar_granite.bat` ejecuta la línea base sobre *test* y deja en `granite.log` la versión de Python y de torch, si hay CUDA disponible y la salida del script. La ejecución final se hizo en el desktop con CUDA y 4 bits.

Con los tipos comunes y el ejemplo, las 207 instrucciones de *test* caben en los 4.096 *tokens* de la ventana dejando 256 para la respuesta, según la medición del 08/11/2026 con el tokenizador de Granite. La más larga es de `uejq-wxrr` (3.051 *tokens*, con una mediana por conjunto entre 1.261 y 3.026), y las consultas de referencia tienen una mediana de 39 *tokens* y un máximo de 71.

## Formato común de predicciones

Las predicciones se escriben con una línea por cada par de la partición, y los modelos ajustados usan el mismo formato, como muestra el ejemplo siguiente.

```json
{"id": "test-0001", "dataset": "3ebi-d83g", "graphql": "{ ... }", "ms": 812.4, "modelo": "granite-8b"}
```

En este formato, `graphql` es la consulta predicha (`null` si no hay), `ms` es la latencia de inferencia, que es opcional, y `modelo` es el nombre de la carpeta de resultados. Los campos adicionales se ignoran, como los que añade Granite (`respuesta`, `ejemplo_id`, `ejemplo_corto` y `tokens_instruccion`).

## Métricas

Cualquier archivo de predicciones se evalúa con los comandos siguientes.

```bash
python3 evaluar.py predicciones/granite-8b/test.jsonl              # usa ../spike-soda3/.env
python3 evaluar.py predicciones/qwen-qlora/test.jsonl --offline    # solo desde la caché de la capa
python3 evaluar.py predicciones/codellama-qlora/test.jsonl --solo-predichos   # tras una prueba con --limite, solo los pares predichos
python3 evaluar.py predicciones/qwen-qlora/reservado.jsonl --salida resultados/prueba   # otra carpeta de salida
```

La partición se deduce del nombre del archivo, aunque se puede indicar con `--particion`. En Windows, `lanzar_evaluar.bat <argumentos>` ejecuta lo mismo y guarda la salida en `evaluar.log`. La siguiente tabla describe las métricas calculadas.

| Métrica | Criterio |
|---|---|
| `valida_sintaxis` | `graphql.parse` no falla |
| `valida_esquema` | `graphql.validate` contra el esquema de la capa no devuelve errores |
| `coincidencia_exacta` | La forma impresa por graphql-core coincide con la de la referencia |
| `coincidencia_estructural` | Igual que la exacta, salvo los valores de `where`, lo que sirve para diagnosticar una estructura acertada con otros valores |
| `exactitud_ejecucion` | **Métrica principal.** Predicción y referencia se ejecutan con la capa y devuelven las mismas filas, comparadas como multiconjunto (en orden si la referencia tiene `orderBy`) y con los números a 6 decimales |

La referencia se ejecuta en el mismo momento que la predicción, así que ambas se comparan sobre la misma instantánea del portal. Como en cualquier exactitud de ejecución, una consulta distinta que devuelva por casualidad el mismo resultado cuenta como acierto. Como comprobación, un archivo de predicciones igual a las referencias de `test.jsonl` obtiene un 100 % en todas las métricas.

## McNemar

Las comparaciones entre modelos se lanzan con los comandos siguientes.

```bash
python3 mcnemar.py resultados/qwen-qlora/test.jsonl resultados/granite-8b/test.jsonl
python3 mcnemar.py resultados/qwen-qlora/test.jsonl resultados/codellama-qlora/test.jsonl
python3 mcnemar.py resultados/qwen-qlora/reservado.jsonl resultados/codellama-qlora/reservado.jsonl
python3 mcnemar.py A.jsonl B.jsonl --metrica coincidencia_exacta --alfa 0.01   # otra métrica u otro nivel
```

El script devuelve en JSON la tabla de contingencia (ambos, solo A, solo B, ninguno), el p-valor exacto, calculado como binomial bilateral sobre los pares discordantes, y el chi-cuadrado con corrección de continuidad.

## Análisis de errores

El análisis de errores se genera con los comandos siguientes a partir de los resultados de `evaluar.py`, sin red.

```bash
python3 analizar_errores.py                                   # granite-8b, codellama-qlora y qwen-qlora
python3 analizar_errores.py --modelos qwen-qlora codellama-qlora
```

El script clasifica cada par con exactitud de ejecución fallida en un tipo de error (sintaxis, fuera del esquema, mayúsculas o tildes, valor mal escrito, columnas, estructura y dos tipos propios del conjunto reservado) y escribe `resultados/analisis_errores.md` y `resultados/analisis_errores.json`.

## Resultados

La siguiente tabla recoge las métricas de las ejecuciones finales, realizadas entre el 29/11/2026 y el 01/12/2026.

| Modelo | Partición | Sintaxis | Esquema | Exacta | Estructural | Ejecución | Inferencia, mediana (ms) |
|---|---|---|---|---|---|---|---|
| `granite-8b` | test (207) | 93,2 % | 41,5 % | 12,1 % | 14,0 % | 17,9 % | 2.269 |
| `codellama-qlora` | test (207) | 100,0 % | 100,0 % | 93,7 % | 95,7 % | **97,1 %** | 3.019 |
| `qwen-qlora` | test (207) | 100,0 % | 99,5 % | 93,2 % | 95,7 % | 96,1 % | 2.440 |
| `codellama-qlora` | reservado (116) | 92,2 % | 84,5 % | 62,1 % | 68,1 % | 68,1 % | 2.627 |
| `qwen-qlora` | reservado (116) | 100,0 % | 100,0 % | 78,4 % | 81,9 % | **79,3 %** | 1.984 |

La prueba de McNemar exacta sobre la exactitud de ejecución da los resultados de la tabla siguiente, con α = 0,05.

| Comparación (A frente a B) | Ambos | Solo A | Solo B | Ninguno | p exacto | Significativa |
|---|---|---|---|---|---|---|
| Qwen frente a Granite, test | 36 | 163 | 1 | 7 | 1,4·10⁻⁴⁷ | Sí |
| CodeLlama frente a Granite, test | 36 | 165 | 1 | 5 | 3,6·10⁻⁴⁸ | Sí |
| Qwen frente a CodeLlama, test | 197 | 2 | 4 | 4 | 0,69 | No |
| Qwen frente a CodeLlama, reservado | 77 | 15 | 2 | 22 | 0,0023 | Sí |

Los resultados permiten extraer las conclusiones siguientes.

- El ajuste con QLoRA eleva la exactitud de ejecución de 17,9 % a 96,1 % (Qwen) y a 97,1 % (CodeLlama) en *test*, de modo que la mejora frente a Granite es de unos 78 a 79 puntos y claramente significativa. La mayor parte de los 170 fallos de Granite son consultas fuera del esquema (107), mientras que los modelos ajustados casi no las producen.
- En *test*, Qwen y CodeLlama no se diferencian de forma significativa, ya que solo discrepan en 6 de los 207 pares.
- En el conjunto reservado, con un esquema no visto, Qwen supera a CodeLlama por 11,2 puntos con una diferencia significativa, y además no genera ninguna consulta inválida, frente a 18 de CodeLlama. De los 24 fallos de Qwen en el reservado, 23 se deben a nombres de minerales recortados (sin «mayor/menor de 3 Mt»), lo que apunta a una dificultad concreta del conjunto más que a un problema general de generalización.

## Limitaciones

La evaluación tiene las limitaciones siguientes, que conviene tener presentes al citar las cifras.

- `evaluar.py` ejecuta las consultas a través de la capa, por lo que sin la caché original consulta el portal vivo y algunas cifras pueden variar si los datos se actualizaron. Para reproducir exactamente los resultados hay que conservar `~/.cache/tfm-graphql/soda.sqlite` y usar `--offline`.
- La exactitud de ejecución puede contar como acierto una consulta distinta que devuelva por casualidad las mismas filas.
- La línea base se evalúa con un ejemplo en contexto y los modelos ajustados sin él, ya que el ajuste reduce el aprovechamiento de los ejemplos (Gao et al., 2024) y cada modelo ajustado se evalúa con el formato con el que se entrenó.
