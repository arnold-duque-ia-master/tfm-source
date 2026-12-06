"""Flujo completo del asistente: pregunta → modelo → GraphQL → capa → datos.gov.co → respuesta.

    a = Asistente(GestorModelos(), Servicio())
    a.responder("Total de hogares beneficiados en Nariño.", "h2yr-zfb2", "qwen-qlora")

La interfaz web (`app.py`) y la línea de comandos (`preguntar.py`) usan esta misma función.
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAIZ = HERE.parent
sys.path.insert(0, str(RAIZ / "capa-graphql"))

from respuesta import aplanar, frase  # noqa: E402

MAX_PREGUNTA = 500
EJEMPLOS_POR_CONJUNTO = 4
RESERVADO = "ni93-8mm5"


def leer(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf8").splitlines() if l.strip()]


class Asistente:
    def __init__(self, gestor, servicio, log_path: Path | None = HERE / "logs" / "preguntas.jsonl"):
        self.gestor = gestor
        self.servicio = servicio
        self.log_path = log_path
        self._conjuntos = None

    def conjuntos(self) -> list[dict]:
        """Conjuntos de la capa con preguntas de ejemplo de test (o del reservado para ni93-8mm5)."""
        if self._conjuntos is None:
            ejemplos: dict[str, list[str]] = {}
            for p in ("test", "reservado"):
                for e in leer(RAIZ / "dataset" / f"{p}.jsonl"):
                    xs = ejemplos.setdefault(e["dataset"], [])
                    if len(xs) < EJEMPLOS_POR_CONJUNTO and e["categoria"] not in {x[1] for x in xs}:
                        xs.append((e["pregunta"], e["categoria"]))
            self._conjuntos = [dict(c, reservado=c["id"] == RESERVADO,
                                    ejemplos=[p for p, _ in ejemplos.get(c["id"], [])])
                               for c in self.servicio.conjuntos()]
        return self._conjuntos

    def _log(self, r: dict):
        if not self.log_path:
            return
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        campos = ("modelo", "dataset", "pregunta", "graphql", "soql", "n_filas", "cache", "tiempos", "errores")
        reg = {k: r.get(k) for k in campos}
        reg["ts"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with open(self.log_path, "a", encoding="utf8") as f:
            f.write(json.dumps(reg, ensure_ascii=False) + "\n")

    def responder(self, pregunta: str, dataset: str, modelo: str) -> dict:
        from modelos import ErrorModelo

        t0 = time.perf_counter()
        pregunta = (pregunta or "").strip()
        r = {"modelo": modelo, "dataset": dataset, "pregunta": pregunta, "graphql": None, "respuesta_modelo": None,
             "soql": None, "columnas": [], "filas": [], "n_filas": 0, "cache": None, "frase": None,
             "aviso": None, "errores": [],
             "tiempos": {"carga_ms": 0.0, "inferencia_ms": None, "capa_ms": None, "total_ms": None}}

        ids = {c["id"] for c in self.conjuntos()}
        if not pregunta:
            r["errores"].append("Escribe una pregunta.")
        elif len(pregunta) > MAX_PREGUNTA:
            r["errores"].append(f"La pregunta supera los {MAX_PREGUNTA} caracteres.")
        if dataset not in ids:
            r["errores"].append(f"Conjunto desconocido: {dataset}")
        if r["errores"]:
            return r

        try:
            g = self.gestor.generar(modelo, pregunta, dataset)
        except ErrorModelo as e:
            r["errores"].append(str(e))
            return self._cerrar(r, t0)
        r.update(graphql=g["graphql"], respuesta_modelo=g["texto"], aviso=g.get("aviso"))
        r["tiempos"].update(carga_ms=g["ms_carga"], inferencia_ms=g["ms_inferencia"])
        if not g["graphql"]:
            r["errores"].append("El modelo no generó ninguna consulta GraphQL.")
            return self._cerrar(r, t0)

        t = time.perf_counter()
        res = self.servicio.ejecutar(g["graphql"])
        r["tiempos"]["capa_ms"] = round((time.perf_counter() - t) * 1000, 1)
        ext = res.get("extensions") or {}
        r.update(soql=ext.get("soql"), cache=ext.get("cache"))
        for e in res.get("errors") or []:
            codigo = (e.get("extensions") or {}).get("code")
            r["errores"].append(f"{codigo}: {e['message']}" if codigo else e["message"])
        data = res.get("data") or {}
        if data:
            raiz, filas = next(iter(data.items()))
            filas = filas or []
            if isinstance(filas, dict):   # introspección u objeto único
                filas = [filas]
            r["columnas"], r["filas"] = aplanar(filas)
            r["n_filas"] = len(filas)
            if ext.get("dataset") and ext["dataset"] != dataset:
                r["aviso"] = (f"El modelo consultó otro conjunto ({ext['dataset']}) en lugar del elegido.")
            if not r["errores"]:
                try:
                    r["frase"] = frase(ext.get("dataset") or dataset, raiz, filas)
                except Exception as e:  # la frase es un añadido: si falla, se muestra igualmente la tabla
                    r["frase"] = None
                    r["aviso"] = f"No se pudo redactar la frase ({type(e).__name__})."
        return self._cerrar(r, t0)

    def _cerrar(self, r: dict, t0: float) -> dict:
        r["tiempos"]["total_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        self._log(r)
        return r
