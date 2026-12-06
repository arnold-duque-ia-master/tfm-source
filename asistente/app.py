"""Interfaz web del asistente Texto-a-GraphQL.

Rutas:
  GET  /                  página del asistente
  GET  /api/estado        dispositivo, cuantización, modelo cargado y modo sin conexión
  GET  /api/modelos       los tres modelos y si están disponibles en este equipo
  GET  /api/conjuntos     conjuntos de la capa con preguntas de ejemplo
  POST /api/preguntar     {"pregunta", "dataset", "modelo"} -> respuesta completa (ver nucleo.py)

Uso:
  python3 app.py                                  # http://127.0.0.1:8001
  python3 app.py --offline                        # la capa solo responde desde la caché
  python3 app.py --precargar qwen-qlora           # carga el modelo al arrancar
  python3 app.py --host 0.0.0.0 --puerto 8001     # accesible desde la red local
"""
from __future__ import annotations

import argparse
from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route

from nucleo import Asistente

ESTATICOS = (Path(__file__).resolve().parent / "estatico").resolve()
TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8"}


def crear_app(asistente: Asistente) -> Starlette:
    async def pagina(request: Request):
        nombre = request.path_params.get("archivo", "index.html")
        f = (ESTATICOS / nombre).resolve()
        if f.parent != ESTATICOS or not f.is_file() or f.suffix not in TIPOS:
            return JSONResponse({"error": "No encontrado"}, status_code=404)
        return FileResponse(f, media_type=TIPOS[f.suffix])

    async def estado(_):
        return JSONResponse(dict(asistente.gestor.estado(), offline=asistente.servicio.cliente.offline))

    async def modelos(_):
        return JSONResponse(asistente.gestor.disponibles())

    async def conjuntos(_):
        return JSONResponse(asistente.conjuntos())

    async def preguntar(request: Request):
        try:
            body = await request.json()
        except ValueError:
            return JSONResponse({"errores": ["Cuerpo JSON no válido"]}, status_code=400)
        if not isinstance(body, dict):
            return JSONResponse({"errores": ["Cuerpo JSON no válido"]}, status_code=400)
        r = await run_in_threadpool(asistente.responder, str(body.get("pregunta", "")),
                                    str(body.get("dataset", "")), str(body.get("modelo", "")))
        return JSONResponse(r)

    return Starlette(routes=[
        Route("/", pagina),
        Route("/estatico/{archivo}", pagina),
        Route("/api/estado", estado),
        Route("/api/modelos", modelos),
        Route("/api/conjuntos", conjuntos),
        Route("/api/preguntar", preguntar, methods=["POST"]),
    ])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--puerto", type=int, default=8001)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--offline", action="store_true", help="la capa solo responde desde la caché")
    ap.add_argument("--dispositivo", default="auto", help="auto, cuda, mps o cpu")
    ap.add_argument("--cuantizacion", default="auto", choices=["auto", "4bit", "ninguna"],
                    help="auto: 4 bits en CUDA y bf16 en el resto")
    ap.add_argument("--adaptadores", type=Path, help="carpeta con <modelo>/adaptador (por defecto, ../ajuste/salidas)")
    ap.add_argument("--precargar", help="modelo que se carga al arrancar (qwen-qlora, codellama-qlora o granite-8b)")
    a = ap.parse_args()

    import uvicorn
    from modelos import GestorModelos
    from servicio import Servicio
    from soda_cliente import SodaCliente

    gestor = GestorModelos(a.dispositivo, a.cuantizacion, a.adaptadores)
    asistente = Asistente(gestor, Servicio(cliente=SodaCliente(offline=a.offline), log_path=None))
    print(f"dispositivo {gestor.dispositivo}, cuantización {gestor.cuantizacion}, "
          f"{'sin conexión (solo caché)' if a.offline else 'en vivo con caché'}")
    for m in gestor.disponibles():
        print(f"  {m['nombre']}: {'disponible' if m['disponible'] else m['motivo']}")
    if a.precargar:
        print(f"cargando {a.precargar}…")
        with gestor.lock:
            print(f"  cargado en {gestor._cargar(a.precargar) / 1000:.1f} s")
    uvicorn.run(crear_app(asistente), host=a.host, port=a.puerto)


if __name__ == "__main__":
    main()
