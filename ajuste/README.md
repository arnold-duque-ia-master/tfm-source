# Ajuste QLoRA (OE3)

Ajuste fino con QLoRA de **Qwen2.5-Coder-7B-Instruct** y **CodeLlama-7B-Instruct** con una configuración idéntica, y predicciones de los modelos ajustados en el formato común de `../evaluacion/`. La línea base, Granite-8B-Code-Instruct sin ajustar, está en `../evaluacion/linea_base_granite.py`. Este documento describe primero los archivos, los modelos y los requisitos previos, después la instalación y el orden de ejecución, y al final la configuración común, las longitudes medidas y el resultado del entrenamiento.

## Archivos

La carpeta contiene los siguientes archivos.

| Archivo | Uso |
|---|---|
| `comun.py` | Configuración del experimento (`CONFIG`), modelos, codificación de los pares y carga en 4 bits |
| `entrenar_qlora.py` | Medición de *tokens*, prueba de memoria y ajuste |
| `predecir.py` | Predicciones con el adaptador, que se escriben en `../evaluacion/predicciones/<nombre>/<particion>.jsonl` |
| `lanzar_ajuste.bat`, `lanzar_qwen.bat` | Lanzadores para Windows que encadenan medición, ajuste, predicciones y evaluación de un modelo |
| `ajuste_codellama.log`, `ajuste_qwen.log` | Registros de las ejecuciones finales de los lanzadores |
| `salidas/<nombre>/` | `tokens.json`, `prueba_memoria.json` y `entrenamiento.json`, que se versionan, y `adaptador/` y `checkpoints/`, que no se versionan por su tamaño |

Los nombres de las ejecuciones son `qwen-qlora` y `codellama-qlora`, y se eligen con `--modelo qwen` o `--modelo codellama`.

## Modelos

Los modelos base se descargan de Hugging Face en la revisión que se indica en la tabla siguiente, que es la que se usó en el entrenamiento y queda registrada en `salidas/<nombre>/entrenamiento.json`.

| Modelo | Hugging Face | Revisión | Licencia |
|---|---|---|---|
| Qwen2.5-Coder-7B-Instruct | [`Qwen/Qwen2.5-Coder-7B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct) | `c03e6d358207e414f1eca0bb1891e29f1db0e242` | Apache 2.0 |
| CodeLlama-7B-Instruct | [`codellama/CodeLlama-7b-Instruct-hf`](https://huggingface.co/codellama/CodeLlama-7b-Instruct-hf) | `22cb240e0292b0b5ab4c17ccd97aa3a2f799cbed` | Llama 2 Community License |
| Granite-8B-Code-Instruct (línea base) | [`ibm-granite/granite-8b-code-instruct-4k`](https://huggingface.co/ibm-granite/granite-8b-code-instruct-4k) | `b996987fb31d62d4cb4a19adad1f06ee8a3d6109` | Apache 2.0 |

Los adaptadores LoRA resultantes no se publican, por lo que para reproducir las predicciones hay que volver a entrenarlos con `entrenar_qlora.py`. Para fijar la misma revisión del modelo base se pasa `--revision <commit>`, ya que por defecto se descarga la última.

## Requisitos previos

El ajuste necesita un equipo con las características siguientes.

- Una GPU NVIDIA con al menos 8 GB de VRAM y CUDA 12.6 o superior, ya que la cuantización en 4 bits de `bitsandbytes` solo funciona con CUDA. El ajuste se hizo en una RTX 3070 Ti de 8 GB con un pico de 5,35 GB (CodeLlama) y 5,95 GB (Qwen).
- Windows o Linux con Python 3.10 o superior. Las ejecuciones finales usaron Python 3.12.10, torch 2.14.1+cu126, transformers 5.24.1, peft 0.22.0 y bitsandbytes 0.50.2.
- Unos 13 GB de disco por modelo para la caché de Hugging Face y conexión a internet para la primera descarga.
- El conjunto de datos de `../dataset/` congelado, porque el ajuste guarda en `entrenamiento.json` la huella SHA-256 de `train.jsonl` y `val.jsonl`.
- Las credenciales de `../spike-soda3/.env` solo para el paso de evaluación, que ejecuta las consultas a través de la capa.

## Instalación

Las dependencias del ajuste y de la evaluación se instalan con los comandos siguientes.

```bash
pip install -r requirements.txt
pip install -r ../evaluacion/requirements.txt    # para evaluar.py y mcnemar.py
```

En Windows, `pip install torch` instala la versión sin CUDA, por lo que hay que instalar PyTorch desde el índice de CUDA antes que el resto (12.6 o superior en `nvidia-smi`).

```powershell
pip uninstall -y torch torchvision torchaudio
pip install torch --index-url https://download.pytorch.org/whl/cu126
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

El último comando debe imprimir una versión con `+cu126` y `True`. De forma opcional, `$env:HF_TOKEN = "hf_..."` acelera la descarga de los modelos y `$env:HF_HUB_DISABLE_SYMLINKS_WARNING = "1"` oculta el aviso de enlaces simbólicos, que no afecta al funcionamiento.

## Orden de ejecución

Los pasos de cada modelo se ejecutan desde esta carpeta en el orden siguiente.

```bash
python3 entrenar_qlora.py --modelo codellama --tokens           # longitudes con el tokenizador, sin GPU → salidas/<nombre>/tokens.json
python3 entrenar_qlora.py --modelo codellama --prueba-memoria   # pico de VRAM y horas estimadas → prueba_memoria.json
python3 entrenar_qlora.py --modelo codellama                    # ajuste completo → adaptador/ y entrenamiento.json
python3 predecir.py --modelo codellama --limite 10              # prueba rápida (evaluar con --solo-predichos)
python3 predecir.py --modelo codellama                          # test
python3 predecir.py --modelo codellama --particion reservado    # ni93-8mm5
cd ../evaluacion && python3 evaluar.py predicciones/codellama-qlora/test.jsonl
```

Los mismos pasos se repiten con `--modelo qwen`. Además, `entrenar_qlora.py` admite `--revision` para fijar el commit del modelo, `--max-seq` para cambiar el control de longitud y `--hf-modelo` para probar la cadena con otro modelo más pequeño, mientras que `predecir.py` admite `--adaptador` para usar otra carpeta, `--cuantizacion ninguna` y `--dispositivo mps` para ejecutar en un MacBook a modo de demostración. La comparación oficial usa siempre las predicciones del desktop en 4 bits, igual que la línea base.

En Windows, los lanzadores ejecutan la cadena completa de un modelo (medición, ajuste, predicciones de *test* y reservado y evaluación de ambas) y escriben el registro en `ajuste_<modelo>.log`.

```bat
lanzar_ajuste.bat codellama
lanzar_ajuste.bat qwen          :: o doble clic en lanzar_qwen.bat
```

## Configuración común (`CONFIG` en `comun.py`)

La siguiente tabla recoge la configuración, que es idéntica para los dos modelos.

| Parámetro | Valor |
|---|---|
| Cuantización | 4 bits NF4, doble cuantización, cómputo en bf16 |
| LoRA | r = 16, alfa = 32, *dropout* = 0,05, módulos `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj` y `down_proj` |
| Optimizador | `paged_adamw_8bit`, tasa 2·10⁻⁴, programador coseno, calentamiento 3 %, `max_grad_norm` 0,3 |
| Lote | 1 por paso × 16 pasos de acumulación (lote efectivo 16) |
| Épocas | 3, conservando la época con menor pérdida en validación |
| Pérdida | Solo sobre la respuesta (consulta GraphQL y fin de turno) |
| Semilla | 20261108 |
| Inferencia | Voraz, hasta 256 *tokens*, sin ejemplo en contexto |

Los valores de LoRA y del optimizador son un punto de partida habitual de QLoRA. Se fijaron tras la prueba de memoria y no se ajustan por modelo, de modo que cambiarlos obliga a reentrenar los dos.

Con lote 1, la respuesta son los últimos *tokens* de la secuencia, y el modelo solo calcula los logits de esas posiciones (`logits_to_keep`), lo que reduce la memoria de forma notable. Con el vocabulario de Qwen (152.000 *tokens*), los logits de una secuencia de 3.000 *tokens* ocuparían unos 1,8 GB en float32, y se comprobó que la pérdida coincide con la de Transformers con etiquetas enmascaradas.

Como con lote 1 no hay relleno, `max_seq_length` solo sirve de control, por lo que el ajuste no trunca nunca y se detiene si algún par lo supera.

## Longitudes medidas (26/11/2026, conjunto sin revisar)

La siguiente tabla muestra las longitudes en *tokens* de los pares de *train* con cada tokenizador.

| Modelo | Instrucción + respuesta (train), mediana / máx. | Respuesta, mediana / máx. | `max_seq_length` |
|---|---|---|---|
| CodeLlama-7B-Instruct | 2.171 / 3.083 | 43 / 82 | 3.136 |
| Qwen2.5-Coder-7B-Instruct | 1.892 / 2.659 | 37 / 67 | 2.688 |

El conjunto más largo es `uejq-wxrr` (mediana de 3.016 *tokens* con CodeLlama) y el más corto, `8yi9-t44c` (unos 1.070). En la instrucción, CodeLlama necesita un 15 % más de *tokens* que Qwen por su tokenizador. El detalle por conjunto y partición está en `salidas/<nombre>/tokens.json`.

## Resultado del entrenamiento

La siguiente tabla resume el entrenamiento final de cada modelo con los 847 pares de *train* y los 191 de *val*, a partir de `salidas/<nombre>/entrenamiento.json`.

| Modelo | Fecha | Pérdida en val. por época (1 / 2 / 3) | Época conservada | Duración | Pico de VRAM |
|---|---|---|---|---|---|
| CodeLlama-7B-Instruct | 30/11/2026 | 0,0067 / **0,0027** / 0,0029 | 2 (`checkpoint-106`) | 2,4 h | 5,35 GB |
| Qwen2.5-Coder-7B-Instruct | 01/12/2026 | 0,0057 / 0,0016 / **0,0010** | 3 (`checkpoint-159`) | 1,9 h | 5,95 GB |

Con estos adaptadores, CodeLlama alcanza una exactitud de ejecución del 97,1 % en *test* y del 68,1 % en el conjunto reservado, mientras que Qwen alcanza el 96,1 % y el 79,3 %, respectivamente. El análisis completo y la comparación con la línea base están en [`../evaluacion/README.md`](../evaluacion/README.md).
