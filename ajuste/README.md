# Ajuste QLoRA (OE3)

Ajuste fino con QLoRA de **Qwen2.5-Coder-7B-Instruct** y **CodeLlama-7B-Instruct** con una configuración idéntica, y predicciones de los modelos ajustados en el formato común de `../evaluacion/`. La línea base (`Granite-8B-Code-Instruct` sin ajustar) está en `../evaluacion/linea_base_granite.py`.

| Archivo | Uso |
|---|---|
| `comun.py` | Configuración del experimento (`CONFIG`), modelos, codificación de los pares y carga en 4 bits |
| `entrenar_qlora.py` | Medición de *tokens*, prueba de memoria y ajuste |
| `predecir.py` | Predicciones con el adaptador → `../evaluacion/predicciones/<nombre>/<particion>.jsonl` |
| `salidas/<nombre>/` | `tokens.json`, `prueba_memoria.json`, `entrenamiento.json` (se versionan) y `adaptador/`, `checkpoints/` (no se versionan) |

Nombres: `qwen-qlora` y `codellama-qlora`.

## Instalación (desktop, RTX 3070 Ti, CUDA)

```bash
pip install -r requirements.txt
pip install -r ../evaluacion/requirements.txt    # para evaluar.py y mcnemar.py
```

**Windows:** `pip install torch` instala la versión sin CUDA. Hay que instalar PyTorch desde el índice de CUDA antes que el resto (12.6 o superior en `nvidia-smi`):

```powershell
pip uninstall -y torch torchvision torchaudio
pip install torch --index-url https://download.pytorch.org/whl/cu126
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

Debe imprimir una versión con `+cu126` y `True`. Opcional: `$env:HF_TOKEN = "hf_..."` acelera la descarga de los modelos (unos 13 GB cada uno) y `$env:HF_HUB_DISABLE_SYMLINKS_WARNING = "1"` oculta el aviso de enlaces simbólicos, que no afecta al funcionamiento.

## Orden de ejecución

```bash
python3 entrenar_qlora.py --modelo codellama --tokens           # sin GPU
python3 entrenar_qlora.py --modelo codellama --prueba-memoria   # pico de VRAM y horas estimadas
python3 entrenar_qlora.py --modelo codellama                    # ajuste completo
python3 predecir.py --modelo codellama --limite 10              # prueba rápida (evaluar con --solo-predichos)
python3 predecir.py --modelo codellama                          # test
python3 predecir.py --modelo codellama --particion reservado    # ni93-8mm5
cd ../evaluacion && python3 evaluar.py predicciones/codellama-qlora/test.jsonl
```

Lo mismo con `--modelo qwen`. Antes de entrenar, el conjunto de datos debe estar revisado y congelado: el ajuste guarda en `entrenamiento.json` la huella SHA-256 de `train.jsonl` y `val.jsonl`.

## Configuración común (`CONFIG` en `comun.py`)

| Parámetro | Valor |
|---|---|
| Cuantización | 4 bits NF4, doble cuantización, cómputo en bf16 |
| LoRA | r = 16, alfa = 32, *dropout* = 0,05; módulos `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj` |
| Optimizador | `paged_adamw_8bit`, tasa 2·10⁻⁴, programador coseno, calentamiento 3 %, `max_grad_norm` 0,3 |
| Lote | 1 por paso × 16 pasos de acumulación (lote efectivo 16) |
| Épocas | 3; se conserva la época con menor pérdida en validación |
| Pérdida | Solo sobre la respuesta (consulta GraphQL + fin de turno) |
| Semilla | 20261108 |
| Inferencia | Voraz, hasta 256 *tokens*, sin ejemplo en contexto |

Los valores de LoRA y del optimizador son un punto de partida habitual de QLoRA. Se fijan tras la prueba de memoria y no se ajustan por modelo: cambiarlos obliga a reentrenar los dos.

**Pérdida y memoria.** Con lote 1, la respuesta son los últimos *tokens* de la secuencia, y el modelo solo calcula los logits de esas posiciones (`logits_to_keep`). Con el vocabulario de Qwen (152.000 *tokens*), los logits de una secuencia de 3.000 *tokens* ocuparían unos 1,8 GB en float32. Comprobado: la pérdida coincide con la de Transformers con etiquetas enmascaradas.

**`max_seq_length`.** Con lote 1 no hay relleno, así que el valor solo sirve de control: el ajuste no trunca nunca y se detiene si algún par lo supera.

## Longitudes medidas (26/11/2026, conjunto sin revisar)

| Modelo | Instrucción + respuesta (train): mediana / máx. | Respuesta: mediana / máx. | `max_seq_length` |
|---|---|---|---|
| CodeLlama-7B-Instruct | 2.171 / 3.083 | 43 / 82 | 3.136 |
| Qwen2.5-Coder-7B-Instruct | 1.892 / 2.659 | 37 / 67 | 2.688 |

El conjunto más largo es `uejq-wxrr` (mediana 3.016 *tokens* con CodeLlama) y el más corto, `8yi9-t44c` (unos 1.070). En la instrucción, CodeLlama necesita un 15 % más de *tokens* que Qwen por su tokenizador. Detalle por conjunto y partición en `salidas/<nombre>/tokens.json`.
