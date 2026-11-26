"""Piezas comunes del ajuste QLoRA y de la inferencia con los modelos ajustados (OE3 y OE4).

Ambos modelos usan exactamente la misma configuración (`CONFIG`), el mismo hardware y la misma pila
(Transformers + PEFT + bitsandbytes), condición de equidad de la comparación (`tfm-internal`, sección 5).
La instrucción es la de `evaluacion/instruccion.py`, en español, sin ejemplo en contexto.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAIZ = HERE.parent
DATASET = RAIZ / "dataset"
SALIDAS = HERE / "salidas"
sys.path.insert(0, str(RAIZ / "evaluacion"))

from instruccion import ejemplo_entrenamiento, mensajes  # noqa: E402

MODELOS = {
    "qwen": {"hf": "Qwen/Qwen2.5-Coder-7B-Instruct", "nombre": "qwen-qlora"},
    "codellama": {"hf": "codellama/CodeLlama-7b-Instruct-hf", "nombre": "codellama-qlora"},
}

# Configuración del experimento: idéntica para los dos modelos (tabla "Configuración del experimento"
# del 3.3, comentario R9 del director). Cambiarla obliga a reentrenar ambos.
CONFIG = {
    "semilla": 20261108,
    "cuantizacion": "4 bits NF4, doble cuantización, cómputo en bf16 (QLoRA)",
    "lora_r": 16,
    "lora_alfa": 32,
    "lora_dropout": 0.05,
    "lora_modulos": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    "tasa_aprendizaje": 2e-4,
    "programador": "cosine",
    "calentamiento": 0.03,
    "epocas": 3,
    "lote_por_dispositivo": 1,          # obligatorio 1: la pérdida usa logits_to_keep (ver entrenar_qlora.py)
    "acumulacion_gradientes": 16,       # lote efectivo 16
    "optimizador": "paged_adamw_8bit",
    "max_grad_norm": 0.3,
    "decaimiento_pesos": 0.0,
    "gradient_checkpointing": True,
    "capas_sin_cuantizar": "bf16 (sin conversión a float32 de embeddings y cabeza de salida)",
    "embeddings_entrada": "en la CPU (búsqueda en tabla, congelada; resultado idéntico y ~1,1 GB menos de VRAM en Qwen)",
    "perdida": "solo sobre los tokens de la respuesta (la consulta GraphQL y el fin de turno)",
    "seleccion": "la época con menor pérdida en validación",
    "max_nuevos_inferencia": 256,
    "decodificacion": "voraz",
}


def leer(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf8").splitlines() if l.strip()]


def huella(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def resolver_revision(modelo: str, revision: str | None) -> str | None:
    """Commit exacto del modelo en Hugging Face, para el Anexo A."""
    if revision:
        return revision
    try:
        from huggingface_hub import model_info
        return model_info(modelo).sha
    except Exception as e:  # sin red: se usa la copia local
        print(f"aviso: no se pudo resolver la revisión de {modelo} ({e}); se usa la copia local")
        return None


def _ids(x) -> list[int]:
    if hasattr(x, "keys"):  # algunas versiones devuelven un BatchEncoding
        x = x["input_ids"]
    return list(x)


def instruccion_ids(tok, pregunta: str, dataset: str) -> list[int]:
    """Instrucción de inferencia (sistema + usuario + inicio del turno del asistente)."""
    return _ids(tok.apply_chat_template(mensajes(pregunta, dataset), add_generation_prompt=True, tokenize=True))


def codificar(tok, par: dict) -> dict:
    """Ids y etiquetas de un par: la pérdida solo se calcula sobre la respuesta.

    La instrucción se tokeniza igual que en la inferencia (`add_generation_prompt=True`), y la respuesta es
    lo que la conversación completa añade a ese prefijo, de modo que el modelo aprende a continuar
    exactamente desde donde empezará a generar."""
    msgs = ejemplo_entrenamiento(par)
    prefijo = _ids(tok.apply_chat_template(msgs[:-1], add_generation_prompt=True, tokenize=True))
    completo = _ids(tok.apply_chat_template(msgs, tokenize=True))
    n = 0
    while n < min(len(prefijo), len(completo)) and prefijo[n] == completo[n]:
        n += 1
    if n < len(prefijo):
        raise ValueError(f"{par['id']}: la conversación completa no empieza por la instrucción "
                         f"(difieren en el token {n}); revisar la plantilla de chat del modelo")
    if tok.eos_token_id is not None and tok.eos_token_id not in completo[n:]:
        # Llama 2/CodeLlama cierra con </s>; Qwen con <|im_end|>. Si la plantilla no cierra, se añade EOS.
        completo = completo + [tok.eos_token_id]
    return {"input_ids": completo, "labels": [-100] * n + completo[n:], "id": par["id"],
            "dataset": par["dataset"], "n_instruccion": n, "n_respuesta": len(completo) - n}


def cargar_tokenizador(modelo_hf: str, revision: str | None):
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(modelo_hf, revision=revision)
    if tok.chat_template is None:
        raise SystemExit(f"{modelo_hf} no trae plantilla de chat; la instrucción la necesita")
    if tok.pad_token_id is None:
        tok.pad_token = tok.unk_token or tok.eos_token
    return tok


def config_4bits():
    import torch
    from transformers import BitsAndBytesConfig
    return BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                              bnb_4bit_compute_dtype=torch.bfloat16)


def kw_dtype(dtype) -> dict:
    """`dtype` en Transformers ≥ 4.56; `torch_dtype` en versiones anteriores."""
    import transformers
    from packaging.version import Version
    return {"dtype" if Version(transformers.__version__) >= Version("4.56") else "torch_dtype": dtype}


def embeddings_en_cpu(modelo):
    """Sustituye la tabla de embeddings de entrada por una copia en la CPU y devuelve su salida a la GPU.

    La capa solo busca filas de una tabla y está congelada, así que el resultado es idéntico. Libera la
    tabla de la VRAM: 152.064 × 3.584 en bf16 ≈ 1,1 GB en Qwen2.5-Coder (0,26 GB en CodeLlama), lo que
    hace caber Qwen en los 8 GB de la RTX 3070 Ti. Se aplica a los dos modelos para que la configuración
    sea la misma. La tabla se guarda como tensor normal, no como parámetro ni búfer, para que ningún
    `.to()` del Trainer o de Accelerate la devuelva a la GPU. No se aplica si los embeddings están atados
    a la cabeza de salida (no es el caso de estos modelos)."""
    import torch
    import torch.nn.functional as F

    if getattr(modelo.config, "tie_word_embeddings", False):
        print("aviso: embeddings atados a la cabeza de salida; se dejan en la GPU")
        return modelo
    emb = modelo.get_input_embeddings()
    if emb.weight.device.type != "cuda":
        return modelo

    class EmbeddingCPU(torch.nn.Module):
        def __init__(self, original):
            super().__init__()
            self.tabla = original.weight.detach().to("cpu")   # atributo normal: .to() no lo mueve
            self.destino = original.weight.device
            self.padding_idx = original.padding_idx
            self.num_embeddings, self.embedding_dim = self.tabla.shape

        @property
        def weight(self):
            return self.tabla

        def forward(self, ids):
            return F.embedding(ids.to("cpu"), self.tabla, self.padding_idx).to(self.destino)

    modelo.set_input_embeddings(EmbeddingCPU(emb))
    del emb
    torch.cuda.empty_cache()
    return modelo
