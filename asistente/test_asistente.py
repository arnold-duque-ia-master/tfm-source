"""Pruebas del asistente sin modelos, sin GPU y sin red. Uso: python3 test_asistente.py  (o pytest)"""
from __future__ import annotations

import sys

from starlette.testclient import TestClient

from nucleo import Asistente  # añade capa-graphql al path
from app import crear_app
from modelos import ErrorModelo, MODELOS
from respuesta import aplanar, frase, numero, valor
from servicio import Servicio
from soda_cliente import Resultado

Q_SUMA = "{ subsidiosViviendaAggregate(where: {departamento: {eq: NARINO}}) { sum { hogares } } }"


class FakeSoda:
    offline = True

    def __init__(self, rows=None):
        self.rows, self.llamadas = rows or [], []

    def consultar(self, dataset, soql, page_size):
        self.llamadas.append((dataset, soql))
        return Resultado(self.rows, 3, True)


class FakeGestor:
    """Devuelve una consulta fija, o lanza un error, sin cargar ningún modelo."""

    def __init__(self, graphql=Q_SUMA, error=None):
        self.graphql, self.error, self.llamadas = graphql, error, []

    def generar(self, nombre, pregunta, dataset):
        self.llamadas.append((nombre, pregunta, dataset))
        if self.error:
            raise ErrorModelo(self.error)
        return {"texto": self.graphql or "no sé", "graphql": self.graphql, "ms_inferencia": 10.0, "ms_carga": 0.0,
                "tokens_instruccion": 100, "ejemplo_id": None, "aviso": None}

    def disponibles(self):
        return [{"nombre": n, "etiqueta": m["etiqueta"], "disponible": True, "motivo": None, "cargado": False}
                for n, m in MODELOS.items()]

    def estado(self):
        return {"dispositivo": "cpu", "cuantizacion": "ninguna", "cargado": None}


def asistente(rows=None, **kw):
    return Asistente(FakeGestor(**kw), Servicio(cliente=FakeSoda(rows), log_path=None), log_path=None)


def test_formato():
    assert numero(1234567) == "1.234.567"
    assert numero(3.456) == "3,46"
    assert numero(12345.0) == "12.345"
    assert valor("SANTA_ROSALIA") == "Santa Rosalia"
    assert valor("2024-10-28T00:00:00.000") == "2024-10-28"
    assert valor(None) == "sin dato"


def test_aplanar():
    cols, filas = aplanar([{"programa": "A", "count": 2, "sum": {"hogares": 5}}, {"programa": "B", "count": 1}])
    assert cols == ["programa", "count", "sum.hogares"]
    assert filas == [["A", 2, 5], ["B", 1, None]]


def test_frases_sin_agrupar():
    assert frase("h2yr-zfb2", "subsidiosViviendaAggregate", [{"sum": {"hogares": 12345.0}}]) == \
        "La suma de hogares beneficiados es 12.345."
    assert frase("h2yr-zfb2", "subsidiosViviendaAggregate", [{"count": 16}]) == \
        "Hay 16 asignaciones de subsidios de vivienda."
    assert frase("h2yr-zfb2", "subsidiosVivienda", [{"municipio": "X"}] * 3).startswith(
        "Se encontraron 3 asignaciones de subsidios de vivienda.")
    assert frase("h2yr-zfb2", "subsidiosViviendaAggregate", []) == "La consulta no devolvió resultados."


def test_frase_agrupada():
    filas = [{"departamento": "VALLE_DEL_CAUCA", "count": 120}, {"departamento": "NARINO", "count": 40}]
    f = frase("h2yr-zfb2", "subsidiosViviendaAggregate", filas)
    assert isinstance(f, str) and f.endswith("."), f
    assert "Valle Del Cauca" in f, f


def test_flujo_completo():
    a = asistente(rows=[{"sum_hogares": "12345"}])
    r = a.responder("Total de hogares beneficiados en Nariño.", "h2yr-zfb2", "qwen-qlora")
    assert not r["errores"], r["errores"]
    assert r["soql"] == "SELECT sum(hogares) AS sum_hogares WHERE departamento = 'NARIÑO' LIMIT 100"
    assert r["columnas"] == ["sum.hogares"] and r["filas"] == [[12345.0]]
    assert r["frase"] == "La suma de hogares beneficiados es 12.345."
    assert r["cache"] is True and r["tiempos"]["inferencia_ms"] == 10.0


def test_errores():
    r = asistente().responder("", "h2yr-zfb2", "qwen-qlora")
    assert r["errores"] == ["Escribe una pregunta."]
    r = asistente().responder("x", "no-existe", "qwen-qlora")
    assert "Conjunto desconocido" in r["errores"][0]
    r = asistente(error="falta el adaptador").responder("x", "h2yr-zfb2", "codellama-qlora")
    assert r["errores"] == ["falta el adaptador"]
    r = asistente(graphql=None).responder("x", "h2yr-zfb2", "granite-8b")
    assert r["errores"] == ["El modelo no generó ninguna consulta GraphQL."]
    r = asistente(graphql="{ subsidiosVivienda { noExiste } }").responder("x", "h2yr-zfb2", "granite-8b")
    assert r["errores"][0].startswith("GRAPHQL_VALIDATION_FAILED"), r["errores"]


def test_api():
    c = TestClient(crear_app(asistente(rows=[{"sum_hogares": "7"}])))
    assert "Asistente Texto-a-GraphQL" in c.get("/").text
    assert c.get("/estatico/app.js").status_code == 200
    assert c.get("/estatico/nada.txt").status_code == 404
    assert c.get("/estatico/..%2Fapp.py").status_code == 404
    cs = c.get("/api/conjuntos").json()
    assert len(cs) == 9 and all(x["ejemplos"] for x in cs)
    assert [x["id"] for x in cs if x["reservado"]] == ["ni93-8mm5"]
    assert len(c.get("/api/modelos").json()) == 3
    assert c.get("/api/estado").json()["offline"] is True
    r = c.post("/api/preguntar", json={"pregunta": "Total", "dataset": "h2yr-zfb2", "modelo": "qwen-qlora"}).json()
    assert r["filas"] == [[7.0]]
    assert c.post("/api/preguntar", content=b"no json").status_code == 400


if __name__ == "__main__":
    fallos = 0
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_"):
            try:
                f()
                print(f"ok   {nombre}")
            except Exception as e:  # noqa: BLE001
                fallos += 1
                print(f"FALLO {nombre}: {type(e).__name__}: {e}")
    print(f"{'todas las pruebas correctas' if not fallos else f'{fallos} prueba(s) fallida(s)'}")
    sys.exit(1 if fallos else 0)
