"""Análisis de errores de los modelos evaluados (capítulo 6).

Clasifica cada par con exactitud de ejecución fallida en un tipo de error y resume la exactitud por
conjunto y por categoría. Lee resultados/<modelo>/<particion>.jsonl (salida de evaluar.py).

Uso (desde esta carpeta):
    python3 analizar_errores.py                      # granite-8b, codellama-qlora y qwen-qlora
    python3 analizar_errores.py --modelos qwen-qlora codellama-qlora

Salida: resultados/analisis_errores.md y resultados/analisis_errores.json
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "resultados"
NOMBRES = {"granite-8b": "Granite-8B (sin ajustar)", "codellama-qlora": "CodeLlama-7B (QLoRA)",
           "qwen-qlora": "Qwen2.5-Coder-7B (QLoRA)"}

TIPOS = {
    "sintaxis": "Sintaxis inválida (llaves o corchetes desbalanceados)",
    "esquema": "Fuera del esquema (campo, argumento o valor de enum inexistente)",
    "mayus_tildes": "Valor de filtro que solo difiere en mayúsculas o tildes",
    "valor": "Valor de filtro mal escrito o recortado",
    "de_3_mt": "Mineral sin «mayor/menor de 3 Mt» (nombre recortado, a menudo con un filtro de precio añadido)",
    "in_como_or": "Filtro `in` reescrito como `_or` con otros valores",
    "columnas": "Columnas devueltas distintas de las pedidas",
    "estructura": "Otra estructura (campo, medida, agregación u orden)",
}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).upper()


def seleccion(q: str) -> str:
    m = re.search(r"\)\s*(\{.*\})\s*\}\s*$", q or "")
    return m.group(1) if m else ""


def cadenas(q: str) -> list[str]:
    return re.findall(r'"([^"]*)"', q or "")


def tipo_error(r: dict) -> str:
    ref, pred = r["graphql_ref"], r.get("graphql_pred") or ""
    if not r["valida_sintaxis"]:
        return "sintaxis"
    if not r["valida_esquema"]:
        return "esquema"
    if re.search(r"(MAYOR|MENOR) DE 3 MT", ref) and not any("DE 3 MT" in norm(x) for x in cadenas(pred)):
        return "de_3_mt"
    if "in: [" in ref and "_or" in pred and "_or" not in ref:
        return "in_como_or"
    if r["coincidencia_estructural"]:
        a, b = cadenas(ref), cadenas(pred)
        if len(a) == len(b) and all(norm(x) == norm(y) for x, y in zip(a, b)):
            return "mayus_tildes"
        return "valor"
    if pred.split(")")[0] == ref.split(")")[0] and seleccion(pred) != seleccion(ref):
        return "columnas"
    return "estructura"


def cargar(modelo: str, part: str) -> list[dict] | None:
    p = RES / modelo / f"{part}.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf8").splitlines() if l.strip()] if p.exists() else None


def pct(a: int, n: int) -> str:
    return f"{100 * a / n:.1f} %".replace(".", ",") if n else "—"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", nargs="*", default=list(NOMBRES))
    args = ap.parse_args()
    datos = {(m, p): cargar(m, p) for m in args.modelos for p in ("test", "reservado")}
    datos = {k: v for k, v in datos.items() if v}
    salida, md = {}, ["# Análisis de errores", "",
                      "Generado por `analizar_errores.py` a partir de `resultados/<modelo>/<particion>.jsonl`.", ""]

    for part in ("test", "reservado"):
        ms = [m for m in args.modelos if (m, part) in datos]
        if not ms:
            continue
        md += [f"## Partición `{part}`", ""]
        # tipos de error
        md += ["### Tipos de error (pares con exactitud de ejecución fallida)", "",
               "| Tipo | " + " | ".join(NOMBRES.get(m, m) for m in ms) + " |",
               "|---|" + "---|" * len(ms)]
        cuentas = {m: Counter(tipo_error(r) for r in datos[(m, part)] if not r["exactitud_ejecucion"]) for m in ms}
        for t, desc in TIPOS.items():
            if any(cuentas[m][t] for m in ms):
                md.append(f"| {desc} | " + " | ".join(str(cuentas[m][t]) for m in ms) + " |")
        md.append("| **Total de fallos** | " + " | ".join(
            f"**{sum(cuentas[m].values())}** de {len(datos[(m, part)])}" for m in ms) + " |")
        md.append("")
        # por conjunto y categoría
        for clave, titulo in (("dataset", "Exactitud de ejecución por conjunto"),
                              ("categoria", "Exactitud de ejecución por categoría")):
            grupos = sorted({r[clave] for m in ms for r in datos[(m, part)]})
            if clave == "dataset" and len(grupos) < 2:
                continue
            md += [f"### {titulo}", "", f"| {'Conjunto' if clave == 'dataset' else 'Categoría'} | n | "
                   + " | ".join(NOMBRES.get(m, m) for m in ms) + " |", "|---|---|" + "---|" * len(ms)]
            for g in grupos:
                fila, n = [], None
                for m in ms:
                    xs = [r for r in datos[(m, part)] if r[clave] == g]
                    n = len(xs)
                    fila.append(pct(sum(r["exactitud_ejecucion"] for r in xs), n))
                md.append(f"| {g} | {n} | " + " | ".join(fila) + " |")
            md.append("")
        if part == "reservado":
            con = lambda r: bool(re.search(r"(MAYOR|MENOR) DE 3 MT", r["graphql_ref"]))
            md += ["### Minerales cuyo nombre incluye «mayor/menor de 3 Mt»", "",
                   "Estos nombres se leen como una comparación numérica (\"Carbón Térmico de la Guajira Mayor de 3 Mt\").", "",
                   "| Subconjunto | n | " + " | ".join(NOMBRES.get(m, m) for m in ms) + " |", "|---|---|" + "---|" * len(ms)]
            for etiqueta, f in (("Con «de 3 Mt» en el valor", con), ("Resto del reservado", lambda r: not con(r))):
                fila, n = [], 0
                for m in ms:
                    xs = [r for r in datos[(m, part)] if f(r)]
                    n = len(xs)
                    fila.append(f"{pct(sum(r['exactitud_ejecucion'] for r in xs), n)} ({sum(r['exactitud_ejecucion'] for r in xs)}/{n})")
                md.append(f"| {etiqueta} | {n} | " + " | ".join(fila) + " |")
            md.append("")
        # detalle de los ajustados
        for m in ms:
            if m == "granite-8b":
                continue
            fallos = [r for r in datos[(m, part)] if not r["exactitud_ejecucion"]]
            md += [f"### Fallos de {NOMBRES.get(m, m)} en `{part}`", "", "| id | Categoría | Tipo | Referencia | Predicción |",
                   "|---|---|---|---|---|"]
            for r in fallos:
                md.append(f"| {r['id']} | {r['categoria']} | {tipo_error(r)} | `{r['graphql_ref']}` | `{r.get('graphql_pred') or ''}` |")
            md.append("")
        salida[part] = {m: {"fallos": sum(cuentas[m].values()), "n": len(datos[(m, part)]),
                            "tipos": dict(cuentas[m])} for m in ms}
        for m in ms:
            ids = defaultdict(list)
            for r in datos[(m, part)]:
                if not r["exactitud_ejecucion"]:
                    ids[tipo_error(r)].append(r["id"])
            salida[part][m]["ids"] = dict(ids)

    (RES / "analisis_errores.md").write_text("\n".join(md) + "\n", encoding="utf8")
    (RES / "analisis_errores.json").write_text(json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    for part, d in salida.items():
        for m, v in d.items():
            print(part, m, v["fallos"], "/", v["n"], v["tipos"])


if __name__ == "__main__":
    main()
