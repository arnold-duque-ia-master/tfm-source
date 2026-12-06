"""Presentación de la respuesta de la capa: tabla aplanada y frase en español.

La frase se construye con plantillas deterministas a partir de las filas devueltas y del léxico de
`dataset/lexico.py`, de modo que nunca contiene una cifra que no esté en los datos.

    columnas, filas = aplanar(data)
    frase("h2yr-zfb2", "subsidiosViviendaAggregate", data)
    # 'La suma de hogares beneficiados es 12.345.'
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "dataset"))

from lexico import LEXICO  # noqa: E402

AGREGADOS = ("sum", "avg", "min", "max", "countDistinct")
NOMBRE_AGREGADO = {"sum": "la suma", "avg": "el promedio", "min": "el mínimo", "max": "el máximo"}


# --- tabla -------------------------------------------------------------------------------------------

def aplanar(filas: list[dict]) -> tuple[list[str], list[list]]:
    """Convierte las filas anidadas de GraphQL (`{"sum": {"hogares": 3}}`) en columnas planas (`sum.hogares`)."""
    columnas: list[str] = []
    planas = []
    for f in filas:
        p = {}
        for k, v in f.items():
            if isinstance(v, dict):
                for k2, v2 in v.items():
                    p[f"{k}.{k2}"] = v2
            else:
                p[k] = v
        for k in p:
            if k not in columnas:
                columnas.append(k)
        planas.append(p)
    return columnas, [[p.get(c) for c in columnas] for p in planas]


# --- formato -----------------------------------------------------------------------------------------

def numero(v) -> str:
    """Formato español: punto de millares y coma decimal, con dos decimales como máximo."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return valor(v)
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = f"{v:,}" if isinstance(v, int) else f"{v:,.2f}".rstrip("0").rstrip(".")
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def valor(v) -> str:
    """Valor legible: los enums (`SANTA_ROSALIA`) pasan a 'Santa Rosalia', y las fechas quedan en AAAA-MM-DD."""
    if v is None:
        return "sin dato"
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return numero(v)
    s = str(v)
    if re.fullmatch(r"[A-Z0-9_]+", s) and "_" in s or re.fullmatch(r"[A-Z]{2,}", s):
        return s.replace("_", " ").title()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T00:00:00(\.0+)?", s):
        return s[:10]
    return s


def _palabras(campo: str) -> str:
    return re.sub(r"(?<!^)([A-Z])", r" \1", campo).lower()


def etiqueta(ds: str, campo: str) -> str:
    """Nombre en español de un campo según el léxico, o el nombre GraphQL separado en palabras."""
    lx = LEXICO.get(ds, {})
    if campo in lx.get("dims", {}):
        return lx["dims"][campo]["np"]
    if campo in lx.get("medidas", {}):
        return lx["medidas"][campo]["np"]
    if (lx.get("tiempo") or {}).get("campo") == campo:
        return lx["tiempo"]["np"]
    if campo in (lx.get("etiquetas") or {}):
        return lx["etiquetas"][campo]
    return _palabras(campo)


def plural(ds: str, campo: str | None = None) -> str:
    """Plural de la unidad de fila del conjunto o, si se indica, de una dimensión."""
    lx = LEXICO.get(ds, {})
    if campo:
        return lx.get("dims", {}).get(campo, {}).get("pl") or _palabras(campo)
    return lx.get("pl", "registros")


def enumerar(partes: list[str]) -> str:
    return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " y " + partes[-1]


# --- frase -------------------------------------------------------------------------------------------

def medidas_de(fila: dict) -> list[tuple[str, str | None, object]]:
    """(agregado, campo, valor) de una fila agregada: `count` y cada campo de sum, avg, min, max y countDistinct."""
    out = []
    if "count" in fila:
        out.append(("count", None, fila["count"]))
    for agg in AGREGADOS:
        for campo, v in (fila.get(agg) or {}).items():
            out.append((agg, campo, v))
    return out


def dimensiones_de(fila: dict) -> list[str]:
    """Campos de agrupación de una fila agregada (los escalares que no son `count`)."""
    return [k for k, v in fila.items() if k != "count" and not isinstance(v, dict)]


def describir_medida(ds: str, agg: str, campo: str | None, v) -> str:
    """Una medida en palabras, por ejemplo 'el promedio de hogares beneficiados es 3,5'."""
    if agg == "count":
        return f"1 {LEXICO.get(ds, {}).get('sg', 'registro')}" if v == 1 else f"{numero(v)} {plural(ds)}"
    if agg == "countDistinct":
        return f"{numero(v)} {plural(ds, campo)} distintos"
    return f"{NOMBRE_AGREGADO[agg]} de {etiqueta(ds, campo)} es {numero(v)}"


def frase_agregada(ds: str, fila: dict) -> str:
    """Agregado sin agrupar: una sola fila con una o varias medidas."""
    medidas = medidas_de(fila)
    conteos = [describir_medida(ds, *m) for m in medidas if m[0] in ("count", "countDistinct")]
    resto = [describir_medida(ds, *m) for m in medidas if m[0] not in ("count", "countDistinct")]
    partes = []
    if conteos:
        partes.append("Hay " + enumerar(conteos))
    if resto:
        texto = enumerar(resto)
        partes.append(texto[0].upper() + texto[1:] if not partes else texto)
    return (", y ".join(partes) if len(partes) > 1 else partes[0]) + "."


def frase_agrupada(ds: str, filas: list[dict], dims: list[str]) -> str:
    """Agregado agrupado por una o varias dimensiones (por ejemplo, total por departamento).

    `filas` llegan en el orden de la consulta (si tenía `orderBy`, la primera es la mayor o la menor).
    `dims` son los campos de agrupación, y `medidas_de(fila)` da las medidas de cada fila.

    No dice "el mayor" ni "el menor", porque la función no sabe si la consulta estaba ordenada. Nombra
    los primeros grupos en el orden recibido y remite a la tabla para el resto."""
    n = len(filas)
    grupos = plural(ds, dims[0]) if len(dims) == 1 else "grupos"
    partes = [] if n == 1 else [f"La consulta devuelve {numero(n)} {grupos}."]
    for fila in filas[:MAX_GRUPOS]:
        partes.append(f"Para {_grupo(fila, dims)}, {_medidas(ds, fila)}.")
    if n > MAX_GRUPOS:
        partes.append(f"Los {numero(n - MAX_GRUPOS)} restantes están en la tabla.")
    return " ".join(partes)


MAX_GRUPOS = 3


def _grupo(fila: dict, dims: list[str]) -> str:
    """Valor del grupo: 'Valle Del Cauca', o 'Valle Del Cauca (2024)' con dos dimensiones."""
    # Los enteros de una dimensión son años o códigos, que no llevan punto de millares (2024, no 2.024).
    vals = [str(v) if isinstance(v, int) and not isinstance(v, bool) else valor(v)
            for v in (fila.get(d) for d in dims)]
    return vals[0] + (f" ({', '.join(vals[1:])})" if len(vals) > 1 else "")


def _medidas(ds: str, fila: dict) -> str:
    """Medidas de una fila en minúscula y sin punto final, reutilizando la frase del agregado sin agrupar."""
    texto = frase_agregada(ds, {k: v for k, v in fila.items() if k == "count" or isinstance(v, dict)})
    return texto[0].lower() + texto[1:-1]


def frase(ds: str, raiz: str, filas: list[dict]) -> str:
    """Resume en una frase la respuesta de la capa para la consulta cuya raíz es `raiz`."""
    if not filas:
        return "La consulta no devolvió resultados."
    if not raiz.endswith("Aggregate"):
        n = len(filas)
        return (f"Se encontró 1 {LEXICO.get(ds, {}).get('sg', 'registro')}." if n == 1 else
                f"Se encontraron {numero(n)} {plural(ds)}.") + " El detalle está en la tabla."
    dims = dimensiones_de(filas[0])
    if not dims:
        return frase_agregada(ds, filas[0])
    return frase_agrupada(ds, filas, dims)
