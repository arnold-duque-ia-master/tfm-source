# tfm-source

Código del Trabajo Fin de Máster *Asistente Texto-a-GraphQL para datos.gov.co: comparativa de Qwen2.5-Coder y CodeLlama ajustados con QLoRA* (UNIR, Máster Universitario en Inteligencia Artificial), de Andrea Paola Castiblanco Carreño y Arnold Humberto Duque Velásquez.

El asistente traduce preguntas en español a consultas GraphQL sobre 9 conjuntos de datos del portal datos.gov.co, que actúa como caso de estudio. Este repositorio contiene la capa GraphQL de solo lectura sobre la API SODA3 del portal, el conjunto de 1.361 pares pregunta → GraphQL, el ajuste con QLoRA de los dos modelos, su evaluación técnica frente a una línea base sin ajustar y la medición de la latencia de la capa. Este documento presenta primero la organización del repositorio y el flujo de trabajo, después los requisitos previos y la puesta en marcha, y al final los resultados principales y las condiciones de uso de los datos.

## Estructura del repositorio

El código se organiza en siete carpetas, una por cada etapa del trabajo más la interfaz del asistente, y cada una tiene su propio README con los comandos detallados.

| Carpeta | Contenido | Documentación |
|---|---|---|
| [`spike-soda3/`](spike-soda3/) | Prueba inicial de la API SODA3, filtrado del catálogo de datos.gov.co, selección de los 9 conjuntos y plantilla de credenciales (`.env.example`) | [`README.md`](spike-soda3/README.md), [`HALLAZGOS.md`](spike-soda3/HALLAZGOS.md), [`CANDIDATOS.md`](spike-soda3/CANDIDATOS.md) |
| [`capa-graphql/`](capa-graphql/) | Capa GraphQL con perfilado de columnas, generación de esquemas, traducción a SoQL, caché SQLite, servidor HTTP con GraphiQL y pruebas | [`README.md`](capa-graphql/README.md), [`CONVENCIONES.md`](capa-graphql/CONVENCIONES.md) |
| [`dataset/`](dataset/) | Conjunto de 1.361 pares pregunta → GraphQL verificados por esquema y por ejecución, con particiones *train*, *val* y *test* y un conjunto reservado | [`README.md`](dataset/README.md) |
| [`ajuste/`](ajuste/) | Ajuste QLoRA común de Qwen2.5-Coder-7B-Instruct y CodeLlama-7B-Instruct y predicciones de los modelos ajustados | [`README.md`](ajuste/README.md) |
| [`evaluacion/`](evaluacion/) | Instrucción en español, línea base con Granite-8B-Code-Instruct, métricas técnicas, análisis de errores y prueba de McNemar | [`README.md`](evaluacion/README.md) |
| [`medicion-latencia/`](medicion-latencia/) | Medición reproducible de la latencia de la capa con y sin caché | [`README.md`](medicion-latencia/README.md) |
| [`asistente/`](asistente/) | Interfaz web y línea de comandos que ejecutan el flujo completo (pregunta → modelo → GraphQL → capa → respuesta) con cualquiera de los tres modelos o comparándolos | [`README.md`](asistente/README.md) |

## Flujo de trabajo

Las carpetas se usan en el orden siguiente, ya que cada etapa consume la salida de la anterior.

1. `spike-soda3/` comprueba el acceso a SODA3, filtra el catálogo y deja los metadatos de los conjuntos candidatos.
2. `capa-graphql/` perfila las columnas, genera un esquema GraphQL por conjunto y traduce cada consulta GraphQL a SoQL, de modo que la ejecución contra el portal queda encapsulada en un servicio con caché.
3. `dataset/` genera preguntas a partir de plantillas, las valida contra el esquema y las ejecuta a través de la capa, por lo que solo conserva pares que devuelven datos reales.
4. `ajuste/` entrena un adaptador QLoRA por modelo con `train.jsonl`, selecciona la época con menor pérdida en `val.jsonl` y escribe las predicciones de `test.jsonl` y `reservado.jsonl`.
5. `evaluacion/` calcula las métricas técnicas de cada archivo de predicciones, compara los modelos con McNemar y clasifica los errores.
6. `medicion-latencia/` mide de forma independiente el tiempo de respuesta de la capa con y sin caché.
7. `asistente/` integra todo lo anterior en una interfaz web, en la que el usuario escribe una pregunta, elige el conjunto y el modelo y obtiene la consulta generada, los datos y una frase en español.

## Requisitos previos

El proyecto se desarrolló en dos equipos, ya que la capa, el conjunto de datos y la evaluación se ejecutan en macOS o Linux, mientras que el ajuste y la inferencia de los modelos de 7.000 y 8.000 millones de parámetros requieren una GPU con CUDA.

| Requisito | Capa, conjunto de datos, evaluación y latencia | Ajuste QLoRA, predicciones y línea base Granite |
|---|---|---|
| Sistema operativo | macOS, Linux o Windows | Windows o Linux con CUDA (el ajuste se hizo en Windows) |
| Python | 3.10 o superior | 3.10 o superior (el ajuste se hizo con 3.12.10) |
| Hardware | Cualquier equipo con conexión a internet | GPU NVIDIA con al menos 8 GB de VRAM (se usó una RTX 3070 Ti) y CUDA 12.6 o superior |
| Dependencias | [`capa-graphql/requirements.txt`](capa-graphql/requirements.txt) | [`ajuste/requirements.txt`](ajuste/requirements.txt) y [`evaluacion/requirements.txt`](evaluacion/requirements.txt) |
| Credenciales | API Key de datos.gov.co (Key ID y Key Secret) | Opcionalmente, un *token* de Hugging Face para acelerar la descarga |
| Espacio en disco | Poco espacio, solo para la caché SQLite de respuestas | Unos 13 GB por modelo descargado |

La API SODA3 exige autenticación para consultar, por lo que antes de ejecutar la capa hay que crear una API Key en el perfil de usuario de datos.gov.co (sección *Developer Settings*). La prueba del 01/11/2026 mostró que un App Token devuelve 403, mientras que la API Key funciona con autenticación básica HTTP.

## Puesta en marcha

El servidor local se instala y se levanta con los siguientes comandos desde la raíz del repositorio.

```bash
python3 -m venv .venv && source .venv/bin/activate     # en Windows: .venv\Scripts\activate
pip install -r capa-graphql/requirements.txt
cp spike-soda3/.env.example spike-soda3/.env            # completar SOCRATA_KEY_ID y SOCRATA_KEY_SECRET
cd capa-graphql && python3 servidor.py                  # http://127.0.0.1:8000/graphql
```

Al abrir `http://127.0.0.1:8000/graphql` en el navegador aparece GraphiQL, desde donde se puede explorar el esquema y probar consultas como la siguiente.

```graphql
{ subsidiosViviendaAggregate(where: {departamento: {eq: NARINO}}) { sum { hogares } } }
```

Las credenciales se leen de `spike-soda3/.env` o de las variables de entorno `SOCRATA_KEY_ID` y `SOCRATA_KEY_SECRET`, y el archivo `.env` está excluido de Git, por lo que no se versiona en ningún momento.

## Asistente

La interfaz del asistente se inicia con los comandos siguientes y se abre en `http://127.0.0.1:8001`. Necesita además las dependencias de inferencia y, para Qwen y CodeLlama, los adaptadores QLoRA, como se explica en [`asistente/README.md`](asistente/README.md).

```bash
pip install -r asistente/requirements.txt
cd asistente && python3 app.py                # o python3 app.py --offline para usar solo la caché
```

## Pruebas

Las pruebas de la capa se ejecutan desde `capa-graphql/`, y las tres primeras no necesitan red.

```bash
cd capa-graphql
python3 test_generador.py      # generación de los 9 esquemas (sin red)
python3 test_traductor.py      # traducción GraphQL → SoQL, las 20 tripletas de referencia coinciden carácter a carácter (sin red)
python3 test_servidor.py       # servicio, rutas HTTP, caché y modo sin conexión
python3 prueba_vivo.py         # 20 consultas de extremo a extremo sobre los 9 conjuntos (requiere credenciales)
```

## Reproducir el experimento completo

La cadena completa, desde el conjunto de datos hasta la comparación estadística, se reproduce con los comandos siguientes. Los detalles y las opciones de cada paso están en el README de cada carpeta.

```bash
# 1. Conjunto de datos (macOS o Linux, con credenciales)
cd dataset && python3 construir.py explorar && python3 construir.py generar \
  && python3 construir.py validar && python3 construir.py particionar && python3 construir.py verificadas

# 2. Línea base y ajuste (desktop con CUDA)
cd ../evaluacion && python3 linea_base_granite.py
cd ../ajuste && python3 entrenar_qlora.py --modelo qwen && python3 predecir.py --modelo qwen \
  && python3 predecir.py --modelo qwen --particion reservado        # igual con --modelo codellama

# 3. Evaluación, comparación y análisis de errores
cd ../evaluacion
python3 evaluar.py predicciones/qwen-qlora/test.jsonl              # igual con cada archivo de predicciones
python3 mcnemar.py resultados/qwen-qlora/test.jsonl resultados/codellama-qlora/test.jsonl
python3 analizar_errores.py
```

En Windows, `ajuste/lanzar_ajuste.bat <modelo>` encadena el ajuste, las predicciones y la evaluación de un modelo y deja el registro en `ajuste/ajuste_<modelo>.log`. Como las particiones, las predicciones y los resultados ya están versionados, `mcnemar.py` y `analizar_errores.py` se pueden ejecutar sin red ni GPU. En cambio, `evaluar.py` vuelve a ejecutar las consultas a través de la capa, por lo que sin la caché original consulta el portal vivo y algunas cifras pueden variar ligeramente si los datos se actualizaron.

## Resultados principales

La siguiente tabla resume las métricas técnicas de los tres modelos, calculadas por `evaluacion/evaluar.py` entre el 29/11/2026 y el 01/12/2026. La exactitud de ejecución es la métrica principal, y el conjunto reservado (`ni93-8mm5`, 116 pares) usa un esquema que los modelos no vieron en el entrenamiento.

| Modelo | Partición | Sintaxis válida | Válida contra el esquema | Coincidencia exacta | Exactitud de ejecución | Inferencia, mediana (ms) |
|---|---|---|---|---|---|---|
| Granite-8B-Code-Instruct, sin ajustar, un ejemplo | test (207) | 93,2 % | 41,5 % | 12,1 % | 17,9 % | 2.269 |
| CodeLlama-7B-Instruct + QLoRA | test (207) | 100,0 % | 100,0 % | 93,7 % | **97,1 %** | 3.019 |
| Qwen2.5-Coder-7B-Instruct + QLoRA | test (207) | 100,0 % | 99,5 % | 93,2 % | 96,1 % | 2.440 |
| CodeLlama-7B-Instruct + QLoRA | reservado (116) | 92,2 % | 84,5 % | 62,1 % | 68,1 % | 2.627 |
| Qwen2.5-Coder-7B-Instruct + QLoRA | reservado (116) | 100,0 % | 100,0 % | 78,4 % | **79,3 %** | 1.984 |

Sobre estos resultados, la prueba de McNemar exacta (α = 0,05) sobre la exactitud de ejecución permite extraer las siguientes conclusiones.

- Los dos modelos ajustados superan a Granite en *test* con una diferencia significativa (p < 10⁻⁴⁶ en ambos casos), lo que supone una mejora de unos 78 a 79 puntos porcentuales.
- En *test*, CodeLlama y Qwen no se diferencian de forma significativa (p = 0,69), ya que solo discrepan en 6 de los 207 pares.
- En el conjunto reservado, Qwen supera a CodeLlama por 11,2 puntos con una diferencia significativa (p = 0,0023), por lo que Qwen generaliza mejor a un esquema no visto.

El detalle por conjunto, por categoría y por tipo de error está en [`evaluacion/resultados/analisis_errores.md`](evaluacion/resultados/analisis_errores.md).

## Datos y licencias

Los conjuntos de datos proceden de datos.gov.co, donde el identificado como `gcq5-hvdx` se publica con licencia CC BY 4.0 y los otros 8 con CC BY-SA 4.0. Ninguno contiene datos personales y, por precaución, la columna `predio` de `gcq5-hvdx` se excluye del esquema. Los modelos base se descargan de Hugging Face y conservan sus licencias originales, que son Apache 2.0 para Qwen2.5-Coder y Granite y la licencia comunitaria de Llama 2 para CodeLlama.
