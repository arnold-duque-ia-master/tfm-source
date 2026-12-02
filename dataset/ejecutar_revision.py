"""Ejecuta las consultas GraphQL de preguntas_verificadas.csv y guarda la SoQL y las filas devueltas.

Toma de preguntas_verificadas.csv solo el id de cada fila; la pregunta y la consulta GraphQL se leen de
train/val/test/reservado.jsonl, que son la fuente fiable (el CSV puede tener la columna
graphql partida por comas si se guardó desde Excel).

Uso (desde la carpeta dataset/):

    python ejecutar_revision.py --guardadas                 # sin red: respuestas guardadas en trabajo/validados.jsonl
    python ejecutar_revision.py                             # en vivo contra datos.gov.co (requiere spike-soda3/.env)
    python ejecutar_revision.py --ids train-0001 test-0042  # solo esos ids
    python ejecutar_revision.py --dataset 3ebi-d83g --filas 10
    python ejecutar_revision.py --offline                   # en vivo, pero solo desde la caché local

Salida: revision_resultados.csv (separador ';', UTF-8 con BOM, se abre directo en Excel).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAPA = HERE.parent / "capa-graphql"


def cargar_pares() -> dict[str, dict]:
    pares = {}
    for nombre in ("train", "val", "test", "reservado"):
        f = HERE / f"{nombre}.jsonl"
        for linea in f.read_text(encoding="utf8").splitlines():
            if linea.strip():
                d = json.loads(linea)
                d["particion"] = nombre
                pares[d["id"]] = d
    return pares


def ids_revision() -> list[str]:
    with open(HERE / "preguntas_verificadas.csv", encoding="utf-8-sig", newline="") as f:
        filas = list(csv.reader(f))
    return [r[0].strip() for r in filas[1:] if r and r[0].strip()]


def respuestas_guardadas() -> dict:
    guardadas = {}
    for linea in (HERE / "trabajo" / "validados.jsonl").read_text(encoding="utf8").splitlines():
        if not linea.strip():
            continue
        v = json.loads(linea)
        if v.get("estado") != "valido":
            continue
        guardadas.setdefault((v["pregunta"], v["graphql"]), v)
        guardadas.setdefault(v["graphql"], v)
    return guardadas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--guardadas", action="store_true", help="usar las respuestas de trabajo/validados.jsonl, sin red")
    ap.add_argument("--offline", action="store_true", help="ejecutar con la capa, pero solo desde la caché")
    ap.add_argument("--ids", nargs="*", help="ids concretos a ejecutar")
    ap.add_argument("--dataset", help="solo un conjunto, p. ej. 3ebi-d83g")
    ap.add_argument("--filas", type=int, default=5, help="filas de la respuesta que se guardan por consulta (por defecto 5)")
    ap.add_argument("--salida", default=str(HERE / "revision_resultados.csv"))
    args = ap.parse_args()

    pares = cargar_pares()
    ids = args.ids or ids_revision()
    if args.dataset:
        ids = [i for i in ids if pares.get(i, {}).get("dataset") == args.dataset]

    if args.guardadas:
        guardadas = respuestas_guardadas()
        svc = None
    else:
        sys.path.insert(0, str(CAPA))
        from servicio import Servicio
        from soda_cliente import SodaCliente
        cliente = SodaCliente(offline=True) if args.offline else SodaCliente()
        svc = Servicio(esquemas=CAPA / "esquemas", cliente=cliente)

    salida = []
    for n, i in enumerate(ids, 1):
        p = pares.get(i)
        if not p:
            salida.append({"id": i, "estado": "id no encontrado en los .jsonl"})
            continue
        fila = {"id": i, "particion": p["particion"], "dataset": p["dataset"], "categoria": p["categoria"],
                "pregunta": p["pregunta"], "graphql": p["graphql"]}
        if svc is None:
            v = guardadas.get((p["pregunta"], p["graphql"])) or guardadas.get(p["graphql"])
            if v:
                fila.update(estado="OK (guardada)", soql=v["soql"], filas=v["filas"],
                            respuesta=json.dumps(v["respuesta"][: args.filas], ensure_ascii=False))
            else:
                fila.update(estado="sin respuesta guardada", soql=p.get("soql", ""), filas=p.get("filas", ""))
        else:
            r = svc.ejecutar(p["graphql"])
            if r.get("errors"):
                fila.update(estado="ERROR", respuesta=json.dumps(r["errors"], ensure_ascii=False))
            else:
                ext = r.get("extensions", {})
                datos = next(iter(r["data"].values()))
                datos = datos if isinstance(datos, list) else [datos]
                fila.update(estado="OK (caché)" if ext.get("cache") else "OK", soql=ext.get("soql", ""),
                            filas=ext.get("filas", len(datos)),
                            respuesta=json.dumps(datos[: args.filas], ensure_ascii=False))
            print(f"[{n}/{len(ids)}] {i} {fila['estado']} filas={fila.get('filas', '')}", flush=True)
        salida.append(fila)

    campos = ["id", "particion", "dataset", "categoria", "pregunta", "graphql", "soql", "filas", "respuesta", "estado"]
    with open(args.salida, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, delimiter=";", quoting=csv.QUOTE_ALL, extrasaction="ignore")
        w.writeheader()
        w.writerows(salida)
    ok = sum(1 for s in salida if str(s.get("estado", "")).startswith("OK"))
    print(f"{ok}/{len(salida)} consultas con respuesta -> {args.salida}")


if __name__ == "__main__":
    main()
