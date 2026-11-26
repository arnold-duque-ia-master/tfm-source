"""Predicciones de un modelo ajustado con QLoRA, en el formato común de `evaluacion/` (OE4).

La instrucción es la misma del entrenamiento, sin ejemplo en contexto (Gao et al., 2024: el ajuste reduce
el aprovechamiento de ejemplos, así que se evalúa con el formato con el que se entrenó). Decodificación
voraz, hasta 256 tokens; la consulta se extrae con `extraer_consulta`, igual que en la línea base.

Uso:
    python3 predecir.py --modelo codellama                       # test → evaluacion/predicciones/codellama-qlora/test.jsonl
    python3 predecir.py --modelo codellama --particion reservado
    python3 predecir.py --modelo qwen --limite 10                # prueba rápida
    python3 predecir.py --modelo qwen --cuantizacion ninguna --dispositivo mps   # MacBook (demostración)

Después: `cd ../evaluacion && python3 evaluar.py predicciones/codellama-qlora/test.jsonl`.
La comparación se hace siempre con las predicciones del desktop en 4 bits, igual que la línea base.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

from comun import (CONFIG, DATASET, MODELOS, RAIZ, SALIDAS, cargar_tokenizador, config_4bits, embeddings_en_cpu,
                   instruccion_ids, kw_dtype, leer)
from instruccion import extraer_consulta


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--modelo", required=True, choices=sorted(MODELOS))
    ap.add_argument("--particion", default="test", choices=["test", "val", "reservado"])
    ap.add_argument("--adaptador", type=Path, help="por defecto, salidas/<nombre>/adaptador")
    ap.add_argument("--cuantizacion", default="4bit", choices=["4bit", "ninguna"])
    ap.add_argument("--dispositivo", default="auto", help="auto, cuda, mps o cpu")
    ap.add_argument("--limite", type=int, help="solo las primeras N preguntas (prueba rápida)")
    args = ap.parse_args()

    import torch
    import transformers
    from peft import PeftModel
    from transformers import AutoModelForCausalLM

    nombre = MODELOS[args.modelo]["nombre"]
    adaptador = args.adaptador or SALIDAS / nombre / "adaptador"
    info_f = adaptador.parent / "entrenamiento.json"
    info = json.loads(info_f.read_text(encoding="utf8")) if info_f.exists() else {}
    modelo_hf = info.get("modelo", MODELOS[args.modelo]["hf"])
    revision = info.get("revision")
    tok = cargar_tokenizador(modelo_hf, revision)

    dev = args.dispositivo
    if dev == "auto":
        dev = "cuda" if torch.cuda.is_available() else (
            "mps" if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available() else "cpu")
    kw = {"revision": revision}
    if args.cuantizacion == "4bit":
        if dev != "cuda":
            raise SystemExit("la cuantización en 4 bits necesita CUDA; usa --cuantizacion ninguna")
        kw.update(quantization_config=config_4bits(), device_map={"": 0}, **kw_dtype(torch.bfloat16))
    else:
        kw.update(kw_dtype(torch.bfloat16 if dev in ("cuda", "mps") else torch.float32))
    base = AutoModelForCausalLM.from_pretrained(modelo_hf, **kw)
    if args.cuantizacion != "4bit":
        base.to(dev)
    else:
        base = embeddings_en_cpu(base)  # misma configuración que en el ajuste
    modelo = PeftModel.from_pretrained(base, str(adaptador))
    modelo.eval()

    pares = leer(DATASET / f"{args.particion}.jsonl")
    if args.limite:
        pares = pares[:args.limite]
    salida = RAIZ / "evaluacion" / "predicciones" / nombre
    salida.mkdir(parents=True, exist_ok=True)
    out = salida / f"{args.particion}.jsonl"
    parcial = salida / f"{args.particion}.jsonl.parcial"   # se renombra al terminar: evaluar.py nunca lee
    t_ini = time.perf_counter()                            # un archivo a medias
    with open(parcial, "w", encoding="utf8") as fh:
        for i, e in enumerate(pares, 1):
            ids = instruccion_ids(tok, e["pregunta"], e["dataset"])
            x = torch.tensor([ids], device=modelo.device)
            t = time.perf_counter()
            with torch.no_grad():
                y = modelo.generate(input_ids=x, attention_mask=torch.ones_like(x),
                                    max_new_tokens=CONFIG["max_nuevos_inferencia"], do_sample=False,
                                    pad_token_id=tok.pad_token_id)
            ms = round((time.perf_counter() - t) * 1000, 1)
            texto = tok.decode(y[0, x.shape[1]:], skip_special_tokens=True)
            fh.write(json.dumps({"id": e["id"], "dataset": e["dataset"], "graphql": extraer_consulta(texto),
                                 "ms": ms, "modelo": nombre, "respuesta": texto, "tokens_instruccion": len(ids)},
                                ensure_ascii=False) + "\n")
            fh.flush()
            if i % 10 == 0:
                print(f"{i}/{len(pares)}", flush=True)

    meta = {"modelo": modelo_hf, "revision": revision, "adaptador": str(adaptador.relative_to(RAIZ))
            if adaptador.is_relative_to(RAIZ) else str(adaptador), "particion": args.particion,
            "pares_evaluados": len(pares), "cuantizacion": args.cuantizacion, "dispositivo": dev,
            "max_nuevos": CONFIG["max_nuevos_inferencia"], "decodificacion": CONFIG["decodificacion"],
            "ejemplo_en_contexto": False, "s_total": round(time.perf_counter() - t_ini),
            "transformers": transformers.__version__, "torch": torch.__version__,
            "python": platform.python_version(), "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    os.replace(parcial, out)
    (salida / f"{args.particion}.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                                                       encoding="utf8")
    print(f"{len(pares)} predicciones en {out}")


if __name__ == "__main__":
    main()
