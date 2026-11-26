"""Ajuste QLoRA de Qwen2.5-Coder-7B-Instruct o CodeLlama-7B-Instruct con la configuración común (OE3).

Tres modos, en este orden:
    python3 entrenar_qlora.py --modelo codellama --tokens          # longitudes (solo tokenizador, sin GPU)
    python3 entrenar_qlora.py --modelo codellama --prueba-memoria  # pico de VRAM y tiempo estimado
    python3 entrenar_qlora.py --modelo codellama                   # ajuste completo

`--tokens` mide cada par de train, val, test y reservado con el tokenizador del modelo y propone
`max_seq_length` (el máximo, redondeado a 64). El ajuste nunca trunca: si un par de train o val supera
`--max-seq`, se detiene con error, porque truncar cortaría la respuesta.

Pérdida: solo sobre los tokens de la respuesta. Con lote 1, la respuesta son los últimos tokens de la
secuencia, así que el modelo calcula los logits solo de esas posiciones (`logits_to_keep`). Con los
152.000 tokens del vocabulario de Qwen, los logits de una secuencia de 3.000 tokens ocuparían unos
1,8 GB en float32; así se evita en una GPU de 8 GB.

Salida: `salidas/<nombre>/` con el adaptador (`adaptador/`), `entrenamiento.json` (configuración,
revisión del modelo, huellas de los datos, versiones, historial de pérdidas, tiempo y pico de memoria),
`tokens.json` y `prueba_memoria.json`.
"""
from __future__ import annotations

import argparse
import inspect
import json
import platform
import statistics
import time
from collections import defaultdict
from datetime import datetime, timezone

from comun import (CONFIG, DATASET, MODELOS, SALIDAS, cargar_tokenizador, codificar, config_4bits,
                   embeddings_en_cpu, huella, kw_dtype, leer, resolver_revision)

PARTICIONES = ["train", "val", "test", "reservado"]


def medir(tok, salida, nombre):
    resumen, maximo = {}, 0
    for part in PARTICIONES:
        codif = [codificar(tok, p) for p in leer(DATASET / f"{part}.jsonl")]
        por_ds = defaultdict(list)
        for c in codif:
            por_ds[c["dataset"]].append(len(c["input_ids"]))
        tot = [len(c["input_ids"]) for c in codif]
        resp = [c["n_respuesta"] for c in codif]
        maximo = max(maximo, max(tot))
        resumen[part] = {
            "pares": len(codif), "total_mediana": statistics.median(tot), "total_max": max(tot),
            "respuesta_mediana": statistics.median(resp), "respuesta_max": max(resp),
            "por_conjunto": {ds: {"n": len(xs), "mediana": statistics.median(xs), "max": max(xs)}
                             for ds, xs in sorted(por_ds.items())},
        }
        print(f"{part}: {len(codif)} pares; total mediana {statistics.median(tot):.0f}, máx {max(tot)}; "
              f"respuesta mediana {statistics.median(resp):.0f}, máx {max(resp)}")
        for ds, xs in sorted(por_ds.items()):
            print(f"    {ds}: mediana {statistics.median(xs):.0f}  máx {max(xs)}")
    propuesto = -(-maximo // 64) * 64
    print(f"{nombre}: máximo {maximo} tokens → max_seq_length propuesto {propuesto}")
    resumen["max_seq_length_propuesto"] = propuesto
    (salida / "tokens.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    return propuesto


class Datos:
    def __init__(self, ejemplos):
        self.ejemplos = ejemplos

    def __len__(self):
        return len(self.ejemplos)

    def __getitem__(self, i):
        e = self.ejemplos[i]
        return {"input_ids": e["input_ids"], "labels": e["labels"]}


def colador(tok):
    import torch

    def f(lote):
        if len(lote) != 1:
            raise ValueError("la pérdida con logits_to_keep exige lote 1 (usa la acumulación de gradientes)")
        e = lote[0]
        ids = torch.tensor([e["input_ids"]])
        return {"input_ids": ids, "attention_mask": torch.ones_like(ids), "labels": torch.tensor([e["labels"]])}
    return f


def entrenador(kw_logits):
    import torch.nn.functional as F
    from transformers import Trainer

    class Entrenador(Trainer):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            # La pérdida es la media por par; el Trainer la divide entre los pasos de acumulación.
            self.model_accepts_loss_kwargs = False

        def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
            labels = inputs.pop("labels")
            n = int((labels[0] != -100).sum())
            extra = {kw_logits: n + 1} if kw_logits else {}
            out = model(**inputs, **extra)
            logits = out.logits[:, -(n + 1):-1, :].float()
            objetivo = labels[:, -n:]
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), objetivo.reshape(-1))
            return (loss, out) if return_outputs else loss

    return Entrenador


def cargar_modelo(modelo_hf, revision):
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM

    if not torch.cuda.is_available():
        causa = (f"PyTorch {torch.__version__} está compilado sin CUDA; en Windows, reinstálalo con "
                 "`pip install torch --index-url https://download.pytorch.org/whl/cu126` (ver README)"
                 if torch.version.cuda is None else
                 f"PyTorch tiene CUDA {torch.version.cuda}, pero no encuentra la GPU: revisa el driver (`nvidia-smi`)")
        raise SystemExit(f"el ajuste QLoRA necesita CUDA (desktop con la RTX 3070 Ti): {causa}")
    modelo = AutoModelForCausalLM.from_pretrained(modelo_hf, revision=revision, quantization_config=config_4bits(),
                                                  device_map={"": 0}, **kw_dtype(torch.bfloat16))
    params = inspect.signature(modelo.forward).parameters
    kw_logits = next((k for k in ("logits_to_keep", "num_logits_to_keep") if k in params), None)
    if kw_logits is None:
        print("aviso: esta versión de Transformers no admite logits_to_keep; se calculan todos los logits")
    modelo.config.use_cache = False
    modelo = embeddings_en_cpu(modelo)  # antes de enable_input_require_grads: su gancho actúa ya en la GPU
    # Sin prepare_model_for_kbit_training: convierte a float32 las capas sin cuantizar, entre ellas los
    # embeddings y la cabeza de salida (≈1 GB más en CodeLlama y ≈4,4 GB en Qwen por su vocabulario de
    # 152.000 tokens), lo que desborda los 8 GB. Se dejan en bf16 y solo se activa lo necesario.
    if CONFIG["gradient_checkpointing"]:
        modelo.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    modelo.enable_input_require_grads()
    lora = LoraConfig(r=CONFIG["lora_r"], lora_alpha=CONFIG["lora_alfa"], lora_dropout=CONFIG["lora_dropout"],
                      target_modules=CONFIG["lora_modulos"], bias="none", task_type="CAUSAL_LM")
    modelo = get_peft_model(modelo, lora)
    modelo.print_trainable_parameters()
    return modelo, kw_logits


def argumentos(salida, pasos_max=None, evaluar=True):
    from transformers import TrainingArguments
    # Transformers 5 eliminó `warmup_ratio`: `warmup_steps` acepta una fracción en [0, 1).
    params = inspect.signature(TrainingArguments.__init__).parameters
    calentamiento = ({"warmup_ratio": CONFIG["calentamiento"]} if "warmup_ratio" in params
                     else {"warmup_steps": CONFIG["calentamiento"]})
    return TrainingArguments(**calentamiento,
        output_dir=str(salida / "checkpoints"), seed=CONFIG["semilla"], data_seed=CONFIG["semilla"],
        num_train_epochs=CONFIG["epocas"], max_steps=pasos_max or -1,
        per_device_train_batch_size=1, per_device_eval_batch_size=1,
        gradient_accumulation_steps=CONFIG["acumulacion_gradientes"],
        learning_rate=CONFIG["tasa_aprendizaje"], lr_scheduler_type=CONFIG["programador"],
        optim=CONFIG["optimizador"], max_grad_norm=CONFIG["max_grad_norm"],
        weight_decay=CONFIG["decaimiento_pesos"], bf16=True,
        gradient_checkpointing=CONFIG["gradient_checkpointing"],
        gradient_checkpointing_kwargs={"use_reentrant": False},
        eval_strategy="epoch" if evaluar else "no", save_strategy="epoch" if evaluar else "no",
        load_best_model_at_end=evaluar, metric_for_best_model="eval_loss", greater_is_better=False,
        save_total_limit=2, logging_steps=10, report_to="none", remove_unused_columns=False,
        prediction_loss_only=True, dataloader_num_workers=0,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--modelo", required=True, choices=sorted(MODELOS))
    ap.add_argument("--revision", help="commit del modelo en Hugging Face; por defecto, el último")
    ap.add_argument("--tokens", action="store_true", help="solo medir longitudes con el tokenizador")
    ap.add_argument("--prueba-memoria", action="store_true",
                    help="2 pasos de optimización con los pares más largos de train")
    ap.add_argument("--max-seq", type=int, help="max_seq_length; por defecto, el propuesto por --tokens")
    ap.add_argument("--hf-modelo", help="otro modelo de Hugging Face, solo para probar la cadena")
    args = ap.parse_args()

    modelo_hf = args.hf_modelo or MODELOS[args.modelo]["hf"]
    nombre = MODELOS[args.modelo]["nombre"] + ("-prueba" if args.hf_modelo else "")
    salida = SALIDAS / nombre
    salida.mkdir(parents=True, exist_ok=True)
    revision = resolver_revision(modelo_hf, args.revision)
    tok = cargar_tokenizador(modelo_hf, revision)

    if args.tokens:
        medir(tok, salida, nombre)
        return

    max_seq = args.max_seq
    if max_seq is None:
        f = salida / "tokens.json"
        max_seq = (json.loads(f.read_text(encoding="utf8"))["max_seq_length_propuesto"] if f.exists()
                   else medir(tok, salida, nombre))
    train = [codificar(tok, p) for p in leer(DATASET / "train.jsonl")]
    val = [codificar(tok, p) for p in leer(DATASET / "val.jsonl")]
    largos = [c["id"] for c in train + val if len(c["input_ids"]) > max_seq]
    if largos:
        raise SystemExit(f"{len(largos)} pares superan max_seq_length={max_seq} (p. ej. {largos[:3]}); "
                         "no se truncan: sube --max-seq o reduce el esquema")

    import torch
    import peft
    import transformers
    from transformers import set_seed

    set_seed(CONFIG["semilla"])
    modelo, kw_logits = cargar_modelo(modelo_hf, revision)
    torch.cuda.reset_peak_memory_stats()
    Entrenador = entrenador(kw_logits)

    if args.prueba_memoria:
        acum = CONFIG["acumulacion_gradientes"]
        largos = sorted(train, key=lambda c: -len(c["input_ids"]))[:acum]
        t = time.perf_counter()
        Entrenador(model=modelo, args=argumentos(salida, pasos_max=2, evaluar=False),
                   train_dataset=Datos(largos * 2), data_collator=colador(tok)).train()
        s_par = (time.perf_counter() - t) / (2 * acum)
        media_largos = statistics.mean(len(c["input_ids"]) for c in largos)
        media_train = statistics.mean(len(c["input_ids"]) for c in train)
        est_epoca_h = s_par * len(train) * media_train / media_largos / 3600
        r = {"modelo": modelo_hf, "revision": revision, "max_seq_length": max_seq,
             "pares_usados": len(largos), "tokens_por_par_prueba": round(media_largos),
             "tokens_por_par_train": round(media_train),
             "pico_asignado_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2),
             "pico_reservado_gb": round(torch.cuda.max_memory_reserved() / 2**30, 2),
             "vram_total_gb": round(torch.cuda.get_device_properties(0).total_memory / 2**30, 2),
             "desborda_vram": torch.cuda.max_memory_reserved() > 0.95 * torch.cuda.get_device_properties(0).total_memory,
             "s_por_par_largo": round(s_par, 2), "horas_por_epoca_estimadas": round(est_epoca_h, 2),
             "horas_totales_estimadas": round(est_epoca_h * CONFIG["epocas"] * 1.15, 2),  # + validación
             "logits_to_keep": kw_logits, "gpu": torch.cuda.get_device_name(0),
             "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        (salida / "prueba_memoria.json").write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n",
                                                    encoding="utf8")
        print(json.dumps(r, ensure_ascii=False, indent=2))
        if r["desborda_vram"]:
            print("AVISO: el pico reservado roza o supera la VRAM. En Windows el driver pasa a la memoria del "
                  "sistema y el entrenamiento se vuelve muy lento. Fija 'CUDA - Sysmem Fallback Policy' en "
                  "'Prefer No Sysmem Fallback' (Panel de control de NVIDIA) para que falle en lugar de ralentizarse.")
        return

    t = time.perf_counter()
    tr = Entrenador(model=modelo, args=argumentos(salida), train_dataset=Datos(train), eval_dataset=Datos(val),
                    data_collator=colador(tok))
    tr.train()
    tr.save_model(str(salida / "adaptador"))
    tok.save_pretrained(str(salida / "adaptador"))
    info = {
        "modelo": modelo_hf, "nombre": nombre, "revision": revision, "config": CONFIG, "max_seq_length": max_seq,
        "datos": {p: {"pares": len(leer(DATASET / f"{p}.jsonl")), "sha256_16": huella(DATASET / f"{p}.jsonl")}
                  for p in ("train", "val")},
        "mejor_checkpoint": tr.state.best_model_checkpoint, "mejor_eval_loss": tr.state.best_metric,
        "historial": tr.state.log_history, "s_total": round(time.perf_counter() - t),
        "pico_asignado_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2),
        "gpu": torch.cuda.get_device_name(0), "logits_to_keep": kw_logits,
        "versiones": {"python": platform.python_version(), "torch": torch.__version__,
                      "transformers": transformers.__version__, "peft": peft.__version__,
                      "bitsandbytes": __import__("bitsandbytes").__version__},
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (salida / "entrenamiento.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf8")
    print(f"adaptador en {salida / 'adaptador'}; mejor eval_loss {tr.state.best_metric}")


if __name__ == "__main__":
    main()
