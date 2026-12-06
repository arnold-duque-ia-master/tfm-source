"""Asistente desde la línea de comandos, sin interfaz web (mismo flujo que app.py).

Uso:
  python3 preguntar.py --modelo qwen-qlora --dataset h2yr-zfb2 "Total de hogares beneficiados en Nariño."
  python3 preguntar.py --modelo granite-8b --dataset gcq5-hvdx --offline "¿Cuántos registros hay en Cumaribo?"
  python3 preguntar.py --modelo qwen-qlora --dataset h2yr-zfb2 --json "…"     # respuesta completa en JSON
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from nucleo import Asistente


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pregunta")
    ap.add_argument("--modelo", required=True, choices=["qwen-qlora", "codellama-qlora", "granite-8b"])
    ap.add_argument("--dataset", required=True, help="identificador del conjunto, por ejemplo h2yr-zfb2")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--dispositivo", default="auto")
    ap.add_argument("--cuantizacion", default="auto", choices=["auto", "4bit", "ninguna"])
    ap.add_argument("--adaptadores", type=Path)
    ap.add_argument("--json", action="store_true", help="imprime la respuesta completa en JSON")
    a = ap.parse_args()

    from modelos import GestorModelos
    from servicio import Servicio
    from soda_cliente import SodaCliente

    asistente = Asistente(GestorModelos(a.dispositivo, a.cuantizacion, a.adaptadores),
                          Servicio(cliente=SodaCliente(offline=a.offline), log_path=None))
    r = asistente.responder(a.pregunta, a.dataset, a.modelo)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return
    print(f"GraphQL  {r['graphql']}")
    print(f"SoQL     {r['soql']}")
    if r["frase"]:
        print(f"\n{r['frase']}\n")
    if r["columnas"]:
        print(" | ".join(r["columnas"]))
        for f in r["filas"][:20]:
            print(" | ".join("" if v is None else str(v) for v in f))
        if r["n_filas"] > 20:
            print(f"… {r['n_filas'] - 20} filas más")
    for e in r["errores"]:
        print(f"error: {e}")
    if r["aviso"]:
        print(f"aviso: {r['aviso']}")
    t = r["tiempos"]
    print(f"\ncarga {t['carga_ms']} ms · inferencia {t['inferencia_ms']} ms · capa {t['capa_ms']} ms · "
          f"total {t['total_ms']} ms · caché {r['cache']}")


if __name__ == "__main__":
    main()
