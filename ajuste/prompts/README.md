## Orden de uso

1. `01-lexico.md`
2. `02-plantillas.md`
3. `03-validacion-y-particiones.md`

Después se ejecutan las fases descritas en `../README.md`.

## Alcance

- Los prompts generan el **código** que produce las preguntas, no el archivo de preguntas directamente.
- Un LLM no garantiza el mismo código en cada ejecución, así que el resultado puede diferir del conjunto publicado.
- La reproducción exacta se obtiene con `construir.py`, `lexico.py`, el caché de datos de la capa y `preguntas_verificadas.csv`.
- No se han probado con un modelo.
