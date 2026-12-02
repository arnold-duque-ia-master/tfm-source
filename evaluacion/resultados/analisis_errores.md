# Análisis de errores

Generado por `analizar_errores.py` a partir de `resultados/<modelo>/<particion>.jsonl`.

## Partición `test`

### Tipos de error (pares con exactitud de ejecución fallida)

| Tipo | Granite-8B (sin ajustar) | CodeLlama-7B (QLoRA) | Qwen2.5-Coder-7B (QLoRA) |
|---|---|---|---|
| Sintaxis inválida (llaves o corchetes desbalanceados) | 14 | 0 | 0 |
| Fuera del esquema (campo, argumento o valor de enum inexistente) | 107 | 0 | 1 |
| Valor de filtro que solo difiere en mayúsculas o tildes | 2 | 3 | 2 |
| Valor de filtro mal escrito o recortado | 0 | 1 | 3 |
| Columnas devueltas distintas de las pedidas | 1 | 1 | 1 |
| Otra estructura (campo, medida, agregación u orden) | 46 | 1 | 1 |
| **Total de fallos** | **170** de 207 | **6** de 207 | **8** de 207 |

### Exactitud de ejecución por conjunto

| Conjunto | n | Granite-8B (sin ajustar) | CodeLlama-7B (QLoRA) | Qwen2.5-Coder-7B (QLoRA) |
|---|---|---|---|---|
| 3ebi-d83g | 29 | 10,3 % | 100,0 % | 93,1 % |
| 8yi9-t44c | 25 | 8,0 % | 96,0 % | 100,0 % |
| gcq5-hvdx | 25 | 28,0 % | 96,0 % | 96,0 % |
| h2yr-zfb2 | 28 | 25,0 % | 100,0 % | 100,0 % |
| kekd-7v7h | 26 | 15,4 % | 92,3 % | 92,3 % |
| nxt2-39c3 | 24 | 37,5 % | 100,0 % | 100,0 % |
| rtai-k9uh | 20 | 15,0 % | 95,0 % | 85,0 % |
| uejq-wxrr | 30 | 6,7 % | 96,7 % | 100,0 % |

### Exactitud de ejecución por categoría

| Categoría | n | Granite-8B (sin ajustar) | CodeLlama-7B (QLoRA) | Qwen2.5-Coder-7B (QLoRA) |
|---|---|---|---|---|
| agrupación doble | 6 | 0,0 % | 100,0 % | 100,0 % |
| agrupación+orden por agregado | 6 | 0,0 % | 100,0 % | 100,0 % |
| año con el máximo | 5 | 0,0 % | 100,0 % | 100,0 % |
| comparación numérica | 8 | 62,5 % | 100,0 % | 100,0 % |
| conteo distinto | 7 | 14,3 % | 100,0 % | 100,0 % |
| conteo por grupo | 7 | 0,0 % | 100,0 % | 85,7 % |
| conteo+año | 7 | 57,1 % | 100,0 % | 100,0 % |
| conteo+filtro | 16 | 12,5 % | 93,8 % | 93,8 % |
| evolución anual | 7 | 0,0 % | 100,0 % | 100,0 % |
| filas+filtro | 16 | 18,8 % | 93,8 % | 100,0 % |
| filas+orden+límite | 8 | 75,0 % | 87,5 % | 87,5 % |
| filtro in | 8 | 25,0 % | 100,0 % | 100,0 % |
| lógica or/not | 8 | 12,5 % | 87,5 % | 75,0 % |
| mínimo y máximo | 8 | 0,0 % | 87,5 % | 87,5 % |
| negación | 8 | 0,0 % | 100,0 % | 100,0 % |
| paginación | 8 | 25,0 % | 100,0 % | 87,5 % |
| promedio por grupo | 8 | 0,0 % | 100,0 % | 100,0 % |
| promedio+filtro | 13 | 15,4 % | 100,0 % | 100,0 % |
| rango de años | 7 | 14,3 % | 100,0 % | 100,0 % |
| rango de fechas | 2 | 50,0 % | 100,0 % | 100,0 % |
| suma+filtro | 10 | 0,0 % | 100,0 % | 100,0 % |
| suma+filtros | 8 | 0,0 % | 100,0 % | 100,0 % |
| texto contiene | 6 | 50,0 % | 100,0 % | 100,0 % |
| texto empieza por | 6 | 66,7 % | 100,0 % | 100,0 % |
| top-N de grupos | 6 | 0,0 % | 100,0 % | 100,0 % |
| varias medidas | 8 | 0,0 % | 87,5 % | 87,5 % |

### Fallos de CodeLlama-7B (QLoRA) en `test`

| id | Categoría | Tipo | Referencia | Predicción |
|---|---|---|---|---|
| test-0041 | lógica or/not | estructura | `{ traficoPeajesAggregate(where: {_or: [{peaje: {eq: "TUTA"}}, {cantidadTrafico: {gt: 44000}}]}) { count } }` | `{ traficoPeajesAggregate(where: {_or: [{peaje: {eq: "TUTA"}}, {valorTarifa: {gt: 44000}}]}) { count } }` |
| test-0065 | filas+orden+límite | columnas | `{ vacunacionAftosaVichada(orderBy: [{totalAftosa: DESC}], limit: 10) { municipio vereda fechaRuv totalAftosa } }` | `{ vacunacionAftosaVichada(orderBy: [{totalAftosa: DESC}], limit: 10) { municipio vereda fechaRuv } }` |
| test-0115 | conteo+filtro | valor | `{ calidadAireAggregate(where: {nombreDelMunicipio: {eq: "BUCARAMANGA"}}) { count } }` | `{ calidadAireAggregate(where: {nombreDelMunicipio: {eq: "BUCARAMAGGA"}}) { count } }` |
| test-0133 | varias medidas | mayus_tildes | `{ calidadAireAggregate(where: {nombreDelMunicipio: {eq: "BOGOTA, D.C."}}) { sum { diasDeExcedencias excedenciasLimiteActual } } }` | `{ calidadAireAggregate(where: {nombreDelMunicipio: {eq: "BOGOTÁ, D.C."}}) { sum { diasDeExcedencias excedenciasLimiteActual } } }` |
| test-0170 | mínimo y máximo | mayus_tildes | `{ indiceGobiernoDigitalAggregate(where: {departamento: {eq: "ANTIOQUIA"}}) { min { puntajeEntidad } max { puntajeEntidad } } }` | `{ indiceGobiernoDigitalAggregate(where: {departamento: {eq: "Antioquia"}}) { min { puntajeEntidad } max { puntajeEntidad } } }` |
| test-0188 | filas+filtro | mayus_tildes | `{ evaluacionesAgricolas(where: {cultivo: {eq: "Caña"}}, limit: 20) { departamento municipio anio produccion } }` | `{ evaluacionesAgricolas(where: {cultivo: {eq: "CANA"}}, limit: 20) { departamento municipio anio produccion } }` |

### Fallos de Qwen2.5-Coder-7B (QLoRA) en `test`

| id | Categoría | Tipo | Referencia | Predicción |
|---|---|---|---|---|
| test-0014 | lógica or/not | valor | `{ energiaZonasNoInterconectadasAggregate(where: {_or: [{localidad: {eq: "MULATOS (LA TOLA - NARIÑO)"}}, {energiaActiva: {gt: 680000}}]}) { count } }` | `{ energiaZonasNoInterconectadasAggregate(where: {_or: [{localidad: {eq: "MULTATOS (LA TOLA - NARIÑO)"}}, {energiaActiva: {gt: 680000}}]}) { count } }` |
| test-0017 | paginación | valor | `{ energiaZonasNoInterconectadas(where: {localidad: {eq: "MULATOS (LA TOLA - NARIÑO)"}}, limit: 20, offset: 20) { departamento municipio anioServicio } }` | `{ energiaZonasNoInterconectadas(where: {localidad: {eq: "MULTATOS (LA TOLA - NARIÑO)"}}, limit: 20, offset: 20) { departamento municipio anioServicio } }` |
| test-0065 | filas+orden+límite | columnas | `{ vacunacionAftosaVichada(orderBy: [{totalAftosa: DESC}], limit: 10) { municipio vereda fechaRuv totalAftosa } }` | `{ vacunacionAftosaVichada(orderBy: [{totalAftosa: DESC}], limit: 10) { municipio vereda totalAftosa } }` |
| test-0115 | conteo+filtro | valor | `{ calidadAireAggregate(where: {nombreDelMunicipio: {eq: "BUCARAMANGA"}}) { count } }` | `{ calidadAireAggregate(where: {nombreDelMunicipio: {eq: "BUCARARAMAG"}}) { count } }` |
| test-0133 | varias medidas | mayus_tildes | `{ calidadAireAggregate(where: {nombreDelMunicipio: {eq: "BOGOTA, D.C."}}) { sum { diasDeExcedencias excedenciasLimiteActual } } }` | `{ calidadAireAggregate(where: {nombreDelMunicipio: {eq: "BOGOTÁ, D.C."}}) { sum { diasDeExcedencias excedenciasLimiteActual } } }` |
| test-0161 | conteo por grupo | estructura | `{ indiceGobiernoDigitalAggregate(orderBy: [{count: DESC}]) { orden count } }` | `{ indiceGobiernoDigitalAggregate(orderBy: [{avg: {puntajeEntidad: DESC}}]) { orden avg { puntajeEntidad } } }` |
| test-0169 | lógica or/not | esquema | `{ indiceGobiernoDigitalAggregate(where: {_or: [{indice: {eq: ESTADO_ABIERTO}}, {puntajeEntidad: {gt: 110}}]}) { count } }` | `{ indiceGobiernoDigitalAggregate(where: {_or: [{indice: {eq: EMPODERAMIENTO_DE_LOS_CIUDATANOS_MEDIANTE_UN_ESTADO_ABIERTO}}, {puntajeEntidad: {gt: 110}}]}) { count } }` |
| test-0170 | mínimo y máximo | mayus_tildes | `{ indiceGobiernoDigitalAggregate(where: {departamento: {eq: "ANTIOQUIA"}}) { min { puntajeEntidad } max { puntajeEntidad } } }` | `{ indiceGobiernoDigitalAggregate(where: {departamento: {eq: "Antioquia"}}) { min { puntajeEntidad } max { puntajeEntidad } } }` |

## Partición `reservado`

### Tipos de error (pares con exactitud de ejecución fallida)

| Tipo | CodeLlama-7B (QLoRA) | Qwen2.5-Coder-7B (QLoRA) |
|---|---|---|
| Sintaxis inválida (llaves o corchetes desbalanceados) | 9 | 0 |
| Fuera del esquema (campo, argumento o valor de enum inexistente) | 9 | 0 |
| Valor de filtro que solo difiere en mayúsculas o tildes | 5 | 0 |
| Valor de filtro mal escrito o recortado | 1 | 1 |
| Mineral sin «mayor/menor de 3 Mt» (nombre recortado, a menudo con un filtro de precio añadido) | 11 | 23 |
| Otra estructura (campo, medida, agregación u orden) | 2 | 0 |
| **Total de fallos** | **37** de 116 | **24** de 116 |

### Exactitud de ejecución por categoría

| Categoría | n | CodeLlama-7B (QLoRA) | Qwen2.5-Coder-7B (QLoRA) |
|---|---|---|---|
| año con el máximo | 1 | 100,0 % | 100,0 % |
| comparación numérica | 8 | 100,0 % | 100,0 % |
| conteo | 1 | 100,0 % | 100,0 % |
| conteo distinto | 2 | 100,0 % | 100,0 % |
| conteo por grupo | 2 | 50,0 % | 100,0 % |
| conteo+año | 6 | 83,3 % | 100,0 % |
| conteo+filtro | 13 | 46,2 % | 46,2 % |
| evolución anual | 6 | 33,3 % | 100,0 % |
| filas+filtro | 10 | 50,0 % | 60,0 % |
| filas+orden+límite | 6 | 100,0 % | 100,0 % |
| filtro in | 6 | 33,3 % | 50,0 % |
| lógica or/not | 5 | 40,0 % | 40,0 % |
| mínimo y máximo | 6 | 83,3 % | 83,3 % |
| mínimo y máximo de fecha | 1 | 100,0 % | 100,0 % |
| negación | 5 | 100,0 % | 100,0 % |
| paginación | 3 | 33,3 % | 33,3 % |
| promedio por grupo | 2 | 100,0 % | 100,0 % |
| promedio+filtro | 10 | 40,0 % | 60,0 % |
| rango de años | 6 | 100,0 % | 100,0 % |
| rango de fechas | 6 | 100,0 % | 100,0 % |
| texto contiene | 8 | 62,5 % | 100,0 % |
| texto empieza por | 3 | 100,0 % | 100,0 % |

### Minerales cuyo nombre incluye «mayor/menor de 3 Mt»

Estos nombres se leen como una comparación numérica ("Carbón Térmico de la Guajira Mayor de 3 Mt").

| Subconjunto | n | CodeLlama-7B (QLoRA) | Qwen2.5-Coder-7B (QLoRA) |
|---|---|---|---|
| Con «de 3 Mt» en el valor | 27 | 7,4 % (2/27) | 11,1 % (3/27) |
| Resto del reservado | 89 | 86,5 % (77/89) | 100,0 % (89/89) |

### Fallos de CodeLlama-7B (QLoRA) en `reservado`

| id | Categoría | Tipo | Referencia | Predicción |
|---|---|---|---|---|
| reservado-0003 | conteo+filtro | mayus_tildes | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MENOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "Carbón Zona Interior Metalúrgico Menor de 3 Mt"}}) { count } }` |
| reservado-0004 | conteo+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR"}, precio: {gte: 3000000}}) { count } }` |
| reservado-0006 | conteo+filtro | mayus_tildes | `{ preciosMineralesAggregate(where: {mineral: {eq: "MINERAL DE MANGANESO"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "Mineral de Manganeso"}}) { count } }` |
| reservado-0008 | conteo+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR"}, precio: {lt: 3000000}}) { count } }` |
| reservado-0009 | conteo+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MAYOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "Carbón Zona Interior Metalúrgico"}, precio: {gt: 3000000}}) { count } }` |
| reservado-0013 | conteo+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN ZONA SANTANDERES TÉRMICO MAYOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "Carbón Zona Santanderes Térmico Mayor"}, precio: {gt: 3}}) { count } }` |
| reservado-0014 | conteo+filtro | valor | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR EL DESCANSO MAYOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR EL DESCANSOS MAYOR DE 3 MT"}}) { count } }` |
| reservado-0020 | conteo+año | estructura | `{ preciosMineralesAggregate(where: {fechaDeResolucionYear: {eq: 2026}}) { count } }` | `{ preciosMineralesAggregate(where: {fechaDeResolucion: {eq: "2026-01-01"}}) { count } }` |
| reservado-0024 | promedio+filtro | mayus_tildes | `{ preciosMineralesAggregate(where: {mineral: {eq: "MINERAL DE MANGANESO"}}) { avg { precio } } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "Mineral de Manganeso"}}) { avg { precio } } }` |
| reservado-0025 | promedio+filtro | esquema | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR DE 3 MT"}}) { avg { precio } } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO"}, fechaDeInicio: {gte: "2020-01-01"}, fechaDeInicio: {lt: "2020-01-03"}, unidad: {eq: M3}}) { avg { precio } } }` |
| reservado-0026 | promedio+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR DE 3 MT"}}) { avg { precio } } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR"}, precio: {gt: 3000}, unidad: {eq: M3}}) { avg { precio } } }` |
| reservado-0028 | promedio+filtro | esquema | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR EL DESCANSO MAYOR DE 3 MT"}}) { avg { precio } } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO"}, sector: {eq: "CESAR"}, descanso: {eq: "DESCANSO MAYOR"}, unidad: {eq: M3}}) { avg { precio } } }` |
| reservado-0029 | promedio+filtro | esquema | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MAYOR DE 3 MT"}}) { avg { precio } } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "Carbón"}, zona: {eq: "Zona Interior Metalúrgico Mayor"}, precio: {gt: 3000}}) { avg { precio } } }` |
| reservado-0030 | promedio+filtro | esquema | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN ZONA SANTANDERES METALÚRGICO MAYOR DE 3 MT"}}) { avg { precio } } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "Carbón"}, fechaDeInicio: {gte: "2010-01-01"}, fechaDeInicio: {lt: "2010-12-31"}, sum: {precio: {gte: 3000000}}}) { avg { precio } } }` |
| reservado-0032 | conteo por grupo | estructura | `{ preciosMineralesAggregate(orderBy: [{count: DESC}]) { mineral count } }` | `{ preciosMineralesAggregate(orderBy: [{avg: {precio: DESC}}]) { mineral avg { precio } } }` |
| reservado-0035 | filas+filtro | esquema | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MENOR DE 3 MT"}}, limit: 10) { precio unidad fechaDeInicio fechaFin } }` | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN"}, zona: {eq: "ZONA INTERIOR METALÚRGICO"}, precio: {lt: 3}}, limit: 10) { precio unidad fechaDeInicio fechaFin } }` |
| reservado-0036 | filas+filtro | de_3_mt | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MAYOR DE 3 MT"}}, limit: 10) { precio unidad fechaDeInicio fechaFin } }` | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MAYOR"}, precio: {gt: 3}}, limit: 10) { precio unidad fechaDeInicio fechaFin } }` |
| reservado-0037 | filas+filtro | de_3_mt | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR LA LOMA Y EL BOQUERÓN MAYOR DE 3 MT"}}, limit: 20) { precio unidad fechaDeInicio fechaFin } }` | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN TÉRMICO"}}, limit: 20, offset: 0) { precio unidad fechaDeInicio fechaFin } }` |
| reservado-0040 | filas+filtro | mayus_tildes | `{ preciosMinerales(where: {mineral: {eq: "MINERAL DE MANGANESO"}}, limit: 5) { precio unidad fechaDeInicio fechaFin } }` | `{ preciosMinerales(where: {mineral: {eq: "Mineral de Manganeso"}}, limit: 5) { precio unidad fechaDeInicio fechaFin } }` |
| reservado-0042 | filas+filtro | de_3_mt | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MAYOR DE 3 MT"}}, limit: 5) { precio unidad fechaDeInicio fechaFin } }` | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MAYOR"}, precio: {gt: 3}}, limit: 5) { precio unidad fechaDeInicio fechaFin } }` |
| reservado-0054 | mínimo y máximo | esquema | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR DE 3 MT"}}) { min { precio } max { precio } } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR"}, unidad: {eq: M3}, limit: 1}) { min { precio } max { precio } } }` |
| reservado-0063 | filtro in | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {in: ["CARBÓN ZONA INTERIOR METALÚRGICO MAYOR DE 3 MT", "CARBÓN TÉRMICO DEL CESAR SECTOR LA LOMA Y EL BOQUERÓN MAYOR DE 3 MT"]}}) { count } }` | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "Carbón Zona Interior Metalúrgico"}}, {mineral: {eq: "Carbón Térmico del Cesar"}}, {_and: [{mineral: {eq: "Carbón Zona Interior Metalúrgico"}}, {precio: {gte: 3000000}}]}, {_and: [{mineral: {eq: "Carbón Térmico del Cesar"}}, {precio: {gte: 3000000}}]}]}) { count } }` |
| reservado-0064 | filtro in | mayus_tildes | `{ preciosMineralesAggregate(where: {mineral: {in: ["CARBÓN TÉRMICO DEL CESAR SECTOR EL DESCANSO MAYOR DE 3 MT", "CARBÓN ZONA SANTANDERES TÉRMICO MAYOR DE 3 MT"]}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {in: ["Carbón Térmico del Cesar Sector el Descanso Mayor de 3 Mt", "Carbón Zona Santanderes Térmico Mayor de 3 Mt"]}}) { count } }` |
| reservado-0067 | filtro in | sintaxis | `{ preciosMineralesAggregate(where: {mineral: {in: ["CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR DE 3 MT", "CARBÓN TÉRMICO DEL CESAR SECTOR EL DESCANSO MAYOR DE 3 MT"]}}) { count } }` | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR"}, {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR EL DESCANSO MAYOR"}}], precio: {gt: 3000000}}) { count } }` |
| reservado-0068 | filtro in | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {in: ["CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR DE 3 MT", "CARBÓN ZONA SANTANDERES METALÚRGICO MAYOR DE 3 MT"]}}) { count } }` | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR"}}, {mineral: {eq: "CARBÓN ZONA SANTANDERES METALÚRGICO MAYOR"}}], precio: {lt: 3000000}}) { count } }` |
| reservado-0072 | evolución anual | sintaxis | `{ preciosMineralesAggregate(where: {unidad: {eq: GRS}}, orderBy: [{fechaDeResolucionYear: ASC}]) { fechaDeResolucionYear avg { precio } } }` | `{ preciosMineralesAggregate(where: {unidad: {eq: GRS}}, orderBy: [{fechaDeResolucionYear: ASC}}` |
| reservado-0073 | evolución anual | sintaxis | `{ preciosMineralesAggregate(where: {unidad: {eq: LB}}, orderBy: [{fechaDeResolucionYear: ASC}]) { fechaDeResolucionYear avg { precio } } }` | `{ preciosMineralesAggregate(where: {unidad: {eq: LB}}, orderBy: [{fechaDeResolucionYear: ASC}}` |
| reservado-0074 | evolución anual | sintaxis | `{ preciosMineralesAggregate(where: {unidad: {eq: M3}}, orderBy: [{fechaDeResolucionYear: ASC}]) { fechaDeResolucionYear avg { precio } } }` | `{ preciosMineralesAggregate(where: {unidad: {eq: M3}}, orderBy: [{fechaDeResolucionYear: ASC}}` |
| reservado-0075 | evolución anual | sintaxis | `{ preciosMineralesAggregate(where: {unidad: {eq: TON}}, orderBy: [{fechaDeResolucionYear: ASC}]) { fechaDeResolucionYear avg { precio } } }` | `{ preciosMineralesAggregate(where: {unidad: {eq: TON}}, orderBy: [{fechaDeResolucionYear: ASC}}` |
| reservado-0077 | texto contiene | esquema | `{ preciosMinerales(where: {mineral: {contains: "mayor"}}, limit: 20) { mineral precio unidad fechaDeInicio } }` | `{ preciosMinerales(where: {mineral: {contains: "mayor"}}, limit: 20) { mineral precio base unidad fechaDeInicio } }` |
| reservado-0081 | texto contiene | esquema | `{ preciosMinerales(where: {mineral: {contains: "magnesio"}}, limit: 20) { mineral precio unidad fechaDeInicio } }` | `{ preciosMinerales(where: {mineral: {contains: "magnesio"}}, limit: 20) { mineral precio base unidad fechaDeInicio } }` |
| reservado-0082 | texto contiene | esquema | `{ preciosMinerales(where: {mineral: {contains: "carbón"}}, limit: 20) { mineral precio unidad fechaDeInicio } }` | `{ preciosMinerales(where: {mineral: {contains: "carbón"}}, limit: 20) { mineral precio base unidad fechaDeInicio } }` |
| reservado-0105 | paginación | sintaxis | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR DE 3 MT"}}, limit: 10, offset: 10) { precio unidad fechaDeInicio } }` | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR"}, limit: 10, offset: 10) { precio unidad fechaDeInicio } }` |
| reservado-0107 | paginación | sintaxis | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR DE 3 MT"}}, limit: 20, offset: 20) { precio unidad fechaDeInicio } }` | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN TÉRMICO"}, sector: {eq: "CESAR"}, fechaDeInicio: {gte: "2019-01-01"}, fechaDeInicio: {lt: "2020-01-01"}, limit: 20, offset: 20) { precio unidad fechaDeInicio } }` |
| reservado-0108 | lógica or/not | de_3_mt | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR DE 3 MT"}}, {precio: {gt: 400000}}]}) { count } }` | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR"}}, {precio: {gt: 400000}}]}) { count } }` |
| reservado-0111 | lógica or/not | sintaxis | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR DE 3 MT"}}, {precio: {gt: 400000}}]}) { count } }` | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR"}, {precio: {gt: 400000}}]}) { count } }` |
| reservado-0112 | lógica or/not | sintaxis | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR DE 3 MT"}}, {precio: {gt: 400000}}]}) { count } }` | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR"}, {precio: {gt: 400000}}]}) { count } }` |

### Fallos de Qwen2.5-Coder-7B (QLoRA) en `reservado`

| id | Categoría | Tipo | Referencia | Predicción |
|---|---|---|---|---|
| reservado-0003 | conteo+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MENOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN"}, precio: {lt: 3000}}) { count } }` |
| reservado-0004 | conteo+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA"}, precio: {gt: 3000}}) { count } }` |
| reservado-0007 | conteo+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR EL DESCANSO MENOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR EL DESCANSO MENOR"}, precio: {lt: 3}}) { count } }` |
| reservado-0008 | conteo+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR"}, precio: {lt: 3000}}) { count } }` |
| reservado-0009 | conteo+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MAYOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN"}, precio: {gt: 3000}}) { count } }` |
| reservado-0011 | conteo+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR LA LOMA Y EL BOQUERÓN MAYOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR LA LOMA Y EL BOQUERÓN MAYOR"}, precio: {gt: 3000}}) { count } }` |
| reservado-0014 | conteo+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR EL DESCANSO MAYOR DE 3 MT"}}) { count } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR EL DESCANSO MAYOR"}, precio: {gt: 3000}}) { count } }` |
| reservado-0025 | promedio+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR DE 3 MT"}}) { avg { precio } } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR"}, precio: {lt: 3000}}) { avg { precio } } }` |
| reservado-0026 | promedio+filtro | valor | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR DE 3 MT"}}) { avg { precio } } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN BASE DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR DE 3 MT."}}) { avg { precio } } }` |
| reservado-0029 | promedio+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MAYOR DE 3 MT"}}) { avg { precio } } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN"}, unidad: {eq: TON}, precio: {gt: 3}}) { avg { precio } } }` |
| reservado-0030 | promedio+filtro | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN ZONA SANTANDERES METALÚRGICO MAYOR DE 3 MT"}}) { avg { precio } } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN"}, unidad: {eq: TON}, precio: {gt: 3}}) { avg { precio } } }` |
| reservado-0035 | filas+filtro | de_3_mt | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MENOR DE 3 MT"}}, limit: 10) { precio unidad fechaDeInicio fechaFin } }` | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN"}, precio: {lt: 3}}, limit: 10) { precio unidad fechaDeInicio fechaFin } }` |
| reservado-0036 | filas+filtro | de_3_mt | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MAYOR DE 3 MT"}}, limit: 10) { precio unidad fechaDeInicio fechaFin } }` | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN"}, precio: {gt: 3}}, limit: 10) { precio unidad fechaDeInicio fechaFin } }` |
| reservado-0037 | filas+filtro | de_3_mt | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR LA LOMA Y EL BOQUERÓN MAYOR DE 3 MT"}}, limit: 20) { precio unidad fechaDeInicio fechaFin } }` | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR LA LOMA Y EL BOQUERÓN MAYOR"}, precio: {gt: 3}}, limit: 20) { precio unidad fechaDeInicio fechaFin } }` |
| reservado-0042 | filas+filtro | de_3_mt | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN ZONA INTERIOR METALÚRGICO MAYOR DE 3 MT"}}, limit: 5) { precio unidad fechaDeInicio fechaFin } }` | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN"}, precio: {gt: 3}}, limit: 5) { precio unidad fechaDeInicio fechaFin } }` |
| reservado-0054 | mínimo y máximo | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR DE 3 MT"}}) { min { precio } max { precio } } }` | `{ preciosMineralesAggregate(where: {mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR"}, precio: {gt: 3000}}) { min { precio } max { precio } } }` |
| reservado-0063 | filtro in | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {in: ["CARBÓN ZONA INTERIOR METALÚRGICO MAYOR DE 3 MT", "CARBÓN TÉRMICO DEL CESAR SECTOR LA LOMA Y EL BOQUERÓN MAYOR DE 3 MT"]}}) { count } }` | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN BASE DE MINERALES"}}, {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR LA LOMA Y EL BOQUERÓN"}}], precio: {gt: 3000000}}) { count } }` |
| reservado-0067 | filtro in | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {in: ["CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR DE 3 MT", "CARBÓN TÉRMICO DEL CESAR SECTOR EL DESCANSO MAYOR DE 3 MT"]}}) { count } }` | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR"}}, {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR EL DESCANSO MAYOR"}}]}) { count } }` |
| reservado-0068 | filtro in | de_3_mt | `{ preciosMineralesAggregate(where: {mineral: {in: ["CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR DE 3 MT", "CARBÓN ZONA SANTANDERES METALÚRGICO MAYOR DE 3 MT"]}}) { count } }` | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN BASE DE MINERALES DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR"}}, {mineral: {eq: "CARBÓN ZONA SANTANDERES METALÚRGICO MAYOR"}, precio: {gt: 3000}}]}) { count } }` |
| reservado-0105 | paginación | de_3_mt | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR DE 3 MT"}}, limit: 10, offset: 10) { precio unidad fechaDeInicio } }` | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA"}, precio: {gt: 3}}, limit: 10, offset: 10) { precio unidad fechaDeInicio } }` |
| reservado-0107 | paginación | de_3_mt | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR DE 3 MT"}}, limit: 20, offset: 20) { precio unidad fechaDeInicio } }` | `{ preciosMinerales(where: {mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR"}, precio: {gt: 3}}, limit: 20, offset: 20) { precio unidad fechaDeInicio } }` |
| reservado-0108 | lógica or/not | de_3_mt | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA MAYOR DE 3 MT"}}, {precio: {gt: 400000}}]}) { count } }` | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DE LA GUAJIRA"}}, {precio: {gt: 400000}}]}) { count } }` |
| reservado-0111 | lógica or/not | de_3_mt | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR DE 3 MT"}}, {precio: {gt: 400000}}]}) { count } }` | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MAYOR"}}, {precio: {gt: 400000}}]}) { count } }` |
| reservado-0112 | lógica or/not | de_3_mt | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO MENOR DE 3 MT"}}, {precio: {gt: 400000}}]}) { count } }` | `{ preciosMineralesAggregate(where: {_or: [{mineral: {eq: "CARBÓN TÉRMICO DEL CESAR SECTOR DE LA JAGUA DE IBIRICO"}}, {precio: {gt: 400000}}]}) { count } }` |

