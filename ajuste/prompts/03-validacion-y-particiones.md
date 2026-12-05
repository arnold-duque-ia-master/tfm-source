# Prompt 3: valores, validación, particiones y columnas

```text
Completa dataset/construir.py con estas fases:
- explorar: por conjunto, consulta a través de la capa los años, los 30 valores más
  frecuentes de cada dimensión, la media y el máximo de cada medida y los meses con datos.
- validar: valida cada candidato contra el esquema, ejecútalo en datos.gov.co y descarta
  los conteos 0, las sumas o promedios nulos y las respuestas sin filas.
- particionar: 70/15/15 estratificado por conjunto y categoría, con ni93-8mm5 reservado.
- columnas: en las consultas de filas, la pregunta nombra las columnas devueltas. Si es
  interrogativa añade "Indica ...", y si es afirmativa añade ": ...". Debe ser idempotente.
- verificadas: copia las preguntas de preguntas_verificadas.csv solo si coinciden id,
  partición, conjunto, categoría y consulta.
```
