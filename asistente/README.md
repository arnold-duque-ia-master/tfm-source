# Asistente Texto-a-GraphQL

Interfaz web que ejecuta de extremo a extremo el flujo definido en el TFM. El usuario escribe una pregunta en español, elige el conjunto de datos y el modelo, el modelo genera la consulta GraphQL, la capa la traduce a SoQL y la ejecuta en datos.gov.co, y la interfaz muestra la respuesta. Se puede elegir entre los tres modelos evaluados o compararlos sobre la misma pregunta. Este documento describe primero el flujo y los archivos, después los requisitos previos, la instalación y el uso, y al final las decisiones de diseño y las limitaciones.

## Flujo

Cada pregunta recorre los pasos siguientes, que reutilizan el código de la evaluación para que el asistente responda exactamente como los modelos evaluados.

1. La interfaz envía la pregunta, el conjunto y el modelo a `POST /api/preguntar`.
2. `modelos.py` construye la instrucción con `evaluacion/instruccion.py`, es decir, el mensaje de sistema y el esquema compacto del conjunto (`capa-graphql/esquemas/<id>.prompt.graphql`). Para Granite añade los tipos comunes y el mismo ejemplo en contexto que en la evaluación.
3. El modelo genera la respuesta con decodificación voraz y hasta 256 *tokens*, y `extraer_consulta` obtiene de ella la consulta GraphQL.
4. `capa-graphql/servicio.py` valida la consulta contra el esquema, la traduce a SoQL, la ejecuta en datos.gov.co (o en la caché) y convierte la respuesta.
5. `respuesta.py` aplana las filas en una tabla y redacta una frase en español con plantillas deterministas y el léxico de `dataset/lexico.py`, de modo que la frase nunca contiene una cifra que no esté en los datos.

Se comprobó que las instrucciones que construye el asistente coinciden *token* a *token* con las de la evaluación (las 646 de Qwen y CodeLlama en *test* y reservado, y el ejemplo en contexto y la longitud de las de Granite).

## Archivos

La carpeta contiene los siguientes archivos.

| Archivo | Contenido |
|---|---|
| `app.py` | Servidor web (Starlette y uvicorn) con la página y la API |
| `preguntar.py` | El mismo flujo desde la línea de comandos, sin interfaz |
| `nucleo.py` | Clase `Asistente`, que encadena modelo, capa y presentación, y registra cada pregunta |
| `modelos.py` | Gestor de los tres modelos, que mantiene uno cargado y lo descarga al pedir otro |
| `respuesta.py` | Tabla aplanada, formato de números en español y frase en lenguaje natural |
| `estatico/` | Página (`index.html`), lógica de la interfaz (`app.js`) y estilos (`estilos.css`), con modo claro y oscuro |
| `test_asistente.py` | Pruebas sin modelos, sin GPU y sin red, con un gestor y un cliente SODA simulados |
| `requirements.txt` | Dependencias de la capa y de la inferencia |
| `logs/preguntas.jsonl` | Registro de cada pregunta con la consulta, la SoQL, los tiempos y los errores (no se versiona) |

## Modelos

La interfaz ofrece los tres modelos de la evaluación, que se resumen en la tabla siguiente.

| Nombre | Modelo | Necesita |
|---|---|---|
| `qwen-qlora` | Qwen2.5-Coder-7B-Instruct con el adaptador QLoRA | `../ajuste/salidas/qwen-qlora/adaptador/` |
| `codellama-qlora` | CodeLlama-7B-Instruct con el adaptador QLoRA | `../ajuste/salidas/codellama-qlora/adaptador/` |
| `granite-8b` | Granite-8B-Code-Instruct sin ajustar, con un ejemplo en contexto | Solo la descarga desde Hugging Face |

Los modelos base se descargan de Hugging Face en la misma revisión que se usó en el TFM (ver [`../ajuste/README.md`](../ajuste/README.md)). Los adaptadores no se versionan, por lo que solo están en el equipo donde se entrenaron. Para usarlos en otro equipo hay que copiar las carpetas `adaptador/` a la misma ruta o indicar otra con `--adaptadores`. Un modelo sin adaptador aparece en la interfaz como no disponible, con el motivo.

## Requisitos previos

El asistente funciona en los dos equipos del proyecto y elige automáticamente el modo de ejecución, como muestra la tabla siguiente.

| Equipo | Dispositivo | Cuantización | Memoria necesaria | Observaciones |
|---|---|---|---|---|
| Desktop con Windows o Linux y GPU NVIDIA | `cuda` | 4 bits NF4, igual que en la evaluación | 8 GB de VRAM (pico medido de 5,35 a 5,95 GB) | Es el modo que reproduce los resultados del TFM |
| Mac con Apple Silicon | `mps` | Ninguna, bf16 | Unos 15 GB para los modelos de 7.000 millones y 16 GB para Granite | Con 24 GB cabe un modelo a la vez, cerrando otras aplicaciones pesadas |
| Cualquier otro equipo | `cpu` | Ninguna, float32 | Unos 30 GB | Funciona, pero cada respuesta tarda minutos |

Además, se necesita Python 3.10 o superior, unos 13 GB de disco por modelo para la caché de Hugging Face y, salvo con `--offline`, las credenciales de datos.gov.co en `../spike-soda3/.env` (ver [`../spike-soda3/README.md`](../spike-soda3/README.md)).

## Instalación

Las dependencias se instalan desde esta carpeta con los comandos siguientes.

```bash
python3 -m venv ../.venv && source ../.venv/bin/activate     # en Windows: ..\.venv\Scripts\activate
pip install -r requirements.txt
cp ../spike-soda3/.env.example ../spike-soda3/.env           # completar SOCRATA_KEY_ID y SOCRATA_KEY_SECRET
```

En Windows hay que instalar antes PyTorch desde el índice de CUDA, ya que `pip install torch` instala la versión sin GPU.

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cu126
pip install -r requirements.txt
```

## Uso

La interfaz web se inicia con los comandos siguientes y se abre en `http://127.0.0.1:8001`.

```bash
python3 app.py                                   # detección automática del dispositivo
python3 app.py --precargar qwen-qlora            # carga el modelo al arrancar, para que la primera pregunta sea rápida
python3 app.py --offline                         # la capa solo responde desde la caché (respaldo para la defensa)
python3 app.py --host 0.0.0.0 --puerto 8001      # accesible desde otro equipo de la red local
python3 app.py --adaptadores /ruta/a/salidas     # adaptadores en otra carpeta (<ruta>/<modelo>/adaptador)
python3 app.py --dispositivo cpu --cuantizacion ninguna
```

En la página se elige el conjunto de datos, cuya descripción y preguntas de ejemplo (tomadas de *test*, o del reservado para `ni93-8mm5`) aparecen debajo, y después el modelo, o la opción de comparar los modelos disponibles. Cada respuesta muestra la frase en español, la tabla de resultados, la consulta GraphQL generada, su traducción a SoQL, la respuesta literal del modelo si difiere de la consulta y los tiempos de carga, inferencia, capa y total, además de si los datos vinieron de la caché o del portal.

El mismo flujo se puede usar sin interfaz desde la línea de comandos.

```bash
python3 preguntar.py --modelo qwen-qlora --dataset h2yr-zfb2 "Total de hogares beneficiados en Nariño."
python3 preguntar.py --modelo granite-8b --dataset gcq5-hvdx --offline "¿Cuántos registros de vacunación hay en Cumaribo?"
python3 preguntar.py --modelo codellama-qlora --dataset 8yi9-t44c --json "…"   # respuesta completa en JSON
```

La API también se puede llamar directamente, por ejemplo desde otro programa.

```bash
curl -s http://127.0.0.1:8001/api/preguntar -H 'Content-Type: application/json' \
  -d '{"pregunta": "Total de hogares beneficiados en Nariño.", "dataset": "h2yr-zfb2", "modelo": "qwen-qlora"}'
```

El servidor ofrece las rutas siguientes.

| Ruta | Uso |
|---|---|
| `GET /` | Página del asistente |
| `GET /api/estado` | Dispositivo, cuantización, modelo cargado y modo sin conexión |
| `GET /api/modelos` | Los tres modelos, si están disponibles y el motivo si no lo están |
| `GET /api/conjuntos` | Conjuntos de la capa con descripción y preguntas de ejemplo |
| `POST /api/preguntar` | Recibe `{"pregunta", "dataset", "modelo"}` y devuelve la consulta, la SoQL, las columnas, las filas, la frase, los tiempos, los avisos y los errores |

## Pruebas

Las pruebas no cargan ningún modelo ni consultan el portal, y se ejecutan con el comando siguiente.

```bash
python3 test_asistente.py          # o python3 -m pytest -q test_asistente.py
```

## Decisiones de diseño

El asistente se construyó con las decisiones siguientes.

- Solo cabe un modelo en memoria, así que el gestor mantiene cargado el último que se usó y lo descarga al pedir otro. Por eso el modo comparación ejecuta los modelos uno tras otro, y cambiar de modelo tarda entre 20 segundos y un minuto la primera vez.
- El conjunto de datos lo elige el usuario, igual que en el entrenamiento y la evaluación, ya que los modelos reciben el esquema de un solo conjunto.
- La frase se genera con plantillas y no con un modelo, para que sea inmediata y no pueda inventar cifras.
- La interfaz usa la misma pila que la capa (Starlette y uvicorn) y no añade dependencias web.
- Con `--offline` la capa solo responde desde la caché, lo que sirve de respaldo si falla la red durante una demostración. Las preguntas que no estén en la caché devuelven un error.

## Limitaciones

El asistente tiene las limitaciones siguientes.

- Granite no se evaluó en `ni93-8mm5`, porque ese conjunto no tiene pares de entrenamiento de los que tomar el ejemplo en contexto. En la interfaz se ejecuta sin ejemplo y se muestra un aviso.
- En MPS y CPU los modelos se ejecutan sin cuantizar, por lo que las consultas pueden diferir ligeramente de las del desktop en 4 bits, que son las de la evaluación oficial.
- La frase en lenguaje natural es una plantilla y puede sonar poco natural en consultas complejas, como agrupaciones dobles o filtros combinados. La tabla siempre muestra los datos completos.
- El servidor está pensado para uso local y no tiene autenticación, así que no conviene exponerlo fuera de la red local.
