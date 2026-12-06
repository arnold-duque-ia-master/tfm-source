"""Carga y ejecución de los tres modelos del TFM para el asistente.

Reutiliza las piezas de la evaluación para que el asistente responda exactamente como los modelos
evaluados:

- la instrucción en español de `evaluacion/instruccion.py` (`mensajes` y `extraer_consulta`);
- la carga en 4 bits de `ajuste/comun.py` en CUDA, o bf16 sin cuantizar en MPS y CPU;
- el ejemplo en contexto fijo por conjunto de `evaluacion/linea_base_granite.py` para Granite.

Solo cabe un modelo en memoria (8 GB de VRAM en el desktop, 24 GB de memoria unificada en el Mac), así
que el gestor mantiene cargado el último que se usó y lo descarga al pedir otro.
"""
from __future__ import annotations

import gc
import json
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAIZ = HERE.parent
sys.path.insert(0, str(RAIZ / "evaluacion"))
sys.path.insert(0, str(RAIZ / "ajuste"))

import comun  # noqa: E402
import linea_base_granite as granite  # noqa: E402
from instruccion import extraer_consulta, mensajes  # noqa: E402


def _revision(nombre: str) -> str | None:
    """Revisión del modelo base registrada en el entrenamiento (versionada en ajuste/salidas)."""
    f = comun.SALIDAS / nombre / "entrenamiento.json"
    return json.loads(f.read_text(encoding="utf8")).get("revision") if f.exists() else None


MODELOS = {
    "qwen-qlora": {
        "etiqueta": "Qwen2.5-Coder-7B-Instruct + QLoRA",
        "hf": comun.MODELOS["qwen"]["hf"], "revision": _revision("qwen-qlora"), "adaptador": True,
    },
    "codellama-qlora": {
        "etiqueta": "CodeLlama-7B-Instruct + QLoRA",
        "hf": comun.MODELOS["codellama"]["hf"], "revision": _revision("codellama-qlora"), "adaptador": True,
    },
    "granite-8b": {
        "etiqueta": "Granite-8B-Code-Instruct (sin ajustar, un ejemplo)",
        "hf": granite.MODELO, "revision": "b996987fb31d62d4cb4a19adad1f06ee8a3d6109", "adaptador": False,
    },
}


class ErrorModelo(Exception):
    """Error que se muestra al usuario tal cual (modelo no disponible, instrucción demasiado larga…)."""


class GestorModelos:
    def __init__(self, dispositivo: str = "auto", cuantizacion: str = "auto", adaptadores: Path | None = None):
        self.pref_dispositivo = dispositivo
        self.pref_cuantizacion = cuantizacion
        self.adaptadores = Path(adaptadores) if adaptadores else comun.SALIDAS
        self.lock = threading.Lock()
        self.actual: str | None = None
        self.modelo = self.tok = None
        self._dispositivo: str | None = None
        train = comun.leer(comun.DATASET / "train.jsonl")
        self.ejemplos = granite.ejemplos_por_conjunto(train)
        self.por_conjunto: dict[str, list[dict]] = {}
        for e in train:
            self.por_conjunto.setdefault(e["dataset"], []).append(e)

    # --- entorno -------------------------------------------------------------------------------------

    @property
    def dispositivo(self) -> str:
        if self._dispositivo is None:
            try:
                import torch
            except ImportError:
                return "sin torch"
            d = self.pref_dispositivo
            if d == "auto":
                d = "cuda" if torch.cuda.is_available() else (
                    "mps" if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available() else "cpu")
            self._dispositivo = d
        return self._dispositivo

    @property
    def cuantizacion(self) -> str:
        if self.pref_cuantizacion != "auto":
            return self.pref_cuantizacion
        return "4bit" if self.dispositivo == "cuda" else "ninguna"

    def ruta_adaptador(self, nombre: str) -> Path:
        return self.adaptadores / nombre / "adaptador"

    def disponibles(self) -> list[dict]:
        out = []
        for nombre, m in MODELOS.items():
            motivo = None
            if self.dispositivo == "sin torch":
                motivo = "falta instalar las dependencias de asistente/requirements.txt (torch, transformers y peft)"
            elif m["adaptador"] and not (self.ruta_adaptador(nombre) / "adapter_config.json").exists():
                motivo = f"falta el adaptador en {self.ruta_adaptador(nombre)}"
            out.append({"nombre": nombre, "etiqueta": m["etiqueta"], "disponible": motivo is None,
                        "motivo": motivo, "cargado": nombre == self.actual})
        return out

    def estado(self) -> dict:
        return {"dispositivo": self.dispositivo, "cuantizacion": self.cuantizacion, "cargado": self.actual}

    # --- carga ---------------------------------------------------------------------------------------

    def _descargar(self):
        if self.modelo is None:
            return
        import torch
        self.modelo = self.tok = None
        self.actual = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            torch.mps.empty_cache()

    def _cargar(self, nombre: str) -> float:
        """Carga el modelo pedido si no es el actual. Devuelve los milisegundos de carga (0 si ya estaba)."""
        if nombre == self.actual:
            return 0.0
        m = MODELOS[nombre]
        if self.dispositivo == "sin torch":
            raise ErrorModelo("Falta instalar torch, transformers y peft (asistente/requirements.txt).")
        if m["adaptador"] and not (self.ruta_adaptador(nombre) / "adapter_config.json").exists():
            raise ErrorModelo(f"{m['etiqueta']} no está disponible porque falta el adaptador en "
                              f"{self.ruta_adaptador(nombre)}. Cópialo desde el equipo donde se entrenó.")
        self._descargar()
        t = time.perf_counter()
        import torch
        from transformers import AutoModelForCausalLM

        dev, cuant = self.dispositivo, self.cuantizacion
        kw = {"revision": m["revision"]}
        if cuant == "4bit":
            if dev != "cuda":
                raise ErrorModelo("La cuantización en 4 bits necesita CUDA. Usa --cuantizacion ninguna.")
            kw.update(quantization_config=comun.config_4bits(), device_map={"": 0}, **comun.kw_dtype(torch.bfloat16))
        else:
            kw.update(comun.kw_dtype(torch.bfloat16 if dev in ("cuda", "mps") else torch.float32))
        tok = comun.cargar_tokenizador(m["hf"], m["revision"])
        modelo = AutoModelForCausalLM.from_pretrained(m["hf"], **kw)
        if cuant != "4bit":
            modelo.to(dev)
        if m["adaptador"]:
            from peft import PeftModel
            if cuant == "4bit":
                modelo = comun.embeddings_en_cpu(modelo)   # misma configuración que en el ajuste
            modelo = PeftModel.from_pretrained(modelo, str(self.ruta_adaptador(nombre)))
        modelo.eval()
        self.modelo, self.tok, self.actual = modelo, tok, nombre
        return round((time.perf_counter() - t) * 1000, 1)

    # --- instrucción ---------------------------------------------------------------------------------

    def _instruccion(self, nombre: str, pregunta: str, dataset: str) -> tuple[list[int], dict | None, str | None]:
        """Ids de la instrucción, ejemplo en contexto usado (solo Granite) y aviso para el usuario."""
        if nombre != "granite-8b":
            return comun.instruccion_ids(self.tok, pregunta, dataset), None, None
        presupuesto = granite.VENTANA - comun.CONFIG["max_nuevos_inferencia"]
        if dataset not in self.ejemplos:
            ids = comun._ids(self.tok.apply_chat_template(mensajes(pregunta, dataset, None, True),
                                                          add_generation_prompt=True, tokenize=True))
            aviso = ("Granite no se evaluó en este conjunto porque no tiene pares de entrenamiento, "
                     "así que se ejecuta sin ejemplo en contexto.")
            if len(ids) > presupuesto:
                raise ErrorModelo("La instrucción excede la ventana de contexto de Granite.")
            return ids, None, aviso
        for ej in (self.ejemplos[dataset], granite.mas_corto(self.por_conjunto[dataset])):
            ids = comun._ids(self.tok.apply_chat_template(mensajes(pregunta, dataset, ej, True),
                                                          add_generation_prompt=True, tokenize=True))
            if len(ids) <= presupuesto:
                return ids, ej, None
        raise ErrorModelo("La instrucción excede la ventana de contexto de Granite (4.096 tokens).")

    # --- generación ----------------------------------------------------------------------------------

    def generar(self, nombre: str, pregunta: str, dataset: str) -> dict:
        if nombre not in MODELOS:
            raise ErrorModelo(f"Modelo desconocido: {nombre}")
        with self.lock:
            ms_carga = self._cargar(nombre)
            import torch
            ids, ejemplo, aviso = self._instruccion(nombre, pregunta, dataset)
            x = torch.tensor([ids], device=self.modelo.device)
            t = time.perf_counter()
            with torch.no_grad():
                y = self.modelo.generate(input_ids=x, attention_mask=torch.ones_like(x),
                                         max_new_tokens=comun.CONFIG["max_nuevos_inferencia"], do_sample=False,
                                         pad_token_id=self.tok.pad_token_id or self.tok.eos_token_id)
            ms = round((time.perf_counter() - t) * 1000, 1)
            texto = self.tok.decode(y[0, x.shape[1]:], skip_special_tokens=True)
        return {"texto": texto, "graphql": extraer_consulta(texto), "ms_inferencia": ms, "ms_carga": ms_carga,
                "tokens_instruccion": len(ids), "ejemplo_id": ejemplo["id"] if ejemplo else None, "aviso": aviso}
