# Prompt 2: plantillas de preguntas

```text
En dataset/construir.py implementa la fase "generar" con las 28 plantillas del anexo,
en ese orden. Cada plantilla elige campos y valores de LEXICO y de
dataset/trabajo/valores.json, construye la consulta GraphQL en la forma canónica de
capa-graphql/CONVENCIONES.md (sección 9) y elige una de sus redacciones.

Reglas:
- Semilla fija 20261101, con un generador aparte para elegir la redacción.
- Por cada conjunto y plantilla genera max(1, round(peso * 1.6)) pares, con un máximo
  de 6 intentos por par pedido.
- Ninguna consulta GraphQL se repite.
- Incluye sin cambios las tripletas de capa-graphql/ejemplos-gcq5-hvdx.jsonl.
- Concuerda género y número, y pon mayúscula inicial.
- En los filtros con rel=true que siguen a una medida, antepón "en los/las <filas>".
- Guarda dataset/trabajo/candidatos.jsonl.
```

## Anexo: plantillas

### 1. conteo (peso 1)

Conteo total, sin filtros.

Redacciones:

- `¿{cu} {pl} hay en total?`
- `Número total de {pl}.`
- `¿{cu} {pl} contiene el conjunto de datos sobre {tema}?`

### 2. conteo+filtro (peso 8)

Conteo con `eq` sobre una dimensión (valor entre los 12 más frecuentes).

Redacciones:

- `¿{cu} {pl} hay {f}?`
- `Número de {pl} {f}.`
- `¿{cu} {pl} se registran {f}?`

### 3. conteo+año (peso 4)

Conteo del año elegido entre los 6 últimos disponibles.

Redacciones:

- `¿{cu} {pl} hay en {y}?`
- `Número de {pl} con {tn} {y}.`
- `¿{cu} {pl} corresponden a {y}?`

### 4. suma+filtro (peso 8)

`sum` de una medida sumable con `eq` sobre una dimensión.

Redacciones:

- `¿Cuál es el total de {n} {f}?`
- `Total de {n} {f}.`
- `Suma de {n} {f}.`

### 5. suma+filtros (peso 6)

`sum` con `eq` sobre una dimensión y sobre el año.

Redacciones:

- `¿Cuál fue el total de {n} {f} en {y}?`
- `Total de {n} {f} durante {y}.`
- `En {y}, ¿cuánto suma {n} {f}?`

### 6. promedio+filtro (peso 6)

`avg` de una medida con `eq` sobre una dimensión.

Redacciones:

- `¿Cuál es el promedio de {n} {f}?`
- `Promedio de {n} por registro {f}.`
- `¿Cuál es el valor medio de {n} {f}?`

### 7. agrupación+orden por agregado (peso 5)

`sum` agrupada por una dimensión (preferir enum), orden DESC. La mitad de las veces filtra por año.

Redacciones:

- `Total de {n} por {g} en {y}, de mayor a menor.`
- `¿Cuánto suma {n} en cada {g} en {y}? Ordena de mayor a menor.`
- `Total de {n} por {g}, de mayor a menor.`
- `¿Cuánto suma {n} en cada {g}? Ordena de mayor a menor.`

### 8. top-N de grupos (peso 5)

`sum` agrupada, orden DESC y límite 3, 5 o 10.

Redacciones:

- `¿Cuáles son {los} {k} {gp} con más {n}?`
- `Los {k} {gp} con mayor total de {n}.`
- `Top {k} de {gp} según el total de {n}.`

### 9. conteo por grupo (peso 4)

`count` agrupado por una dimensión, orden DESC.

Redacciones:

- `¿{cu} {pl} hay por {g}?`
- `Número de {pl} por {g}, de mayor a menor.`
- `Distribución de {pl} por {g}.`

### 10. filas+filtro (peso 6)

Hasta 4 columnas de `mostrar`, `eq` sobre una dimensión, límite 5, 10 o 20.

Redacciones:

- `Muestra {k} {pl} {f}.`
- `Lista {k} {pl} {f}.`
- `Dame {k} {pl} {f}.`

### 11. filas+orden+límite (peso 5)

Filas ordenadas por una medida (DESC en el 75%, si no ASC), límite 3, 5 o 10.

Redacciones:

- `Muestra {los} {k} {pl} con {mm} {n}.`
- `¿Cuáles son {los} {k} {pl} con {mm} {n}?`

### 12. mínimo y máximo (peso 4)

`min` y `max` de una medida, la mitad de las veces con filtro `eq`.

Redacciones:

- `¿Cuáles son el mínimo y el máximo de {n} {f}?`
- `Valor mínimo y máximo de {n} {f}.`
- `¿Cuáles son el mínimo y el máximo de {n}?`
- `Rango de {n}: mínimo y máximo.`

### 13. comparación numérica (peso 5)

Conteo con `gt`, `gte` o `lt` contra la media de la medida por 0.5, 1, 2 o 5, redondeada.

Redacciones:

- `¿En {cu} {pl} el valor de «{n}» es {pal} {x}?`
- `Número de {pl} en los que «{n}» es {pal} {x}.`
- `¿{CU} {pl} tienen un valor de «{n}» {pal} {x}?`

### 14. filtro in (peso 4)

Conteo con `in` sobre dos valores de los 10 más frecuentes.

Redacciones:

- `¿{cu} {pl} hay {f}?`
- `Número de {pl} {f}.`

### 15. conteo distinto (peso 3)

`countDistinct` de una dimensión, opcionalmente agrupado por un enum.

Redacciones:

- `¿{cu} {xp} distint{oa}s hay en cada {g}?`
- `Número de {xp} diferentes por {g}.`
- `¿{cu} {xp} distint{oa}s aparecen en los datos?`
- `Número de {xp} diferentes.`

### 16. evolución anual (peso 4)

`sum` o `avg` por año en orden ascendente, filtro opcional. Omitir si el conjunto tiene `sin_evolucion`.

Redacciones:

- `Evolución del {p} de {n} por {tn}{f}.`
- `{P2} de {n} por {tn}{f}, en orden cronológico.`

### 17. texto contiene (peso 5)

`contains` con una palabra de 4 o más letras, como conteo o como listado (límite 20).

Redacciones:

- `¿{cu} {pl} hay en {gp} cuyo nombre contiene «{w}»?`
- `Número de {pl} de {gp} que contienen «{w}» en el nombre.`
- `Lista los {pl} cuyo {g} contiene «{w}».`
- `Muestra los registros de {gp} que contienen «{w}».`

### 18. rango de años (peso 4)

Conteo o suma entre dos años (`gte` y `lte`). Requiere al menos 3 años.

Redacciones:

- `Total de {n} entre {a} y {b}.`
- `¿Cuánto suma {n} desde {a} hasta {b}?`
- `¿{cu} {pl} hay entre {a} y {b}?`
- `Número de {pl} desde {a} hasta {b}.`

### 19. varias medidas (peso 3)

Dos medidas sumadas (o promediadas) con un filtro `eq`.

Redacciones:

- `{P2} de {n} {f}.`
- `¿Cuál es el {p} de {n} {f}?`

### 20. negación (peso 4)

Conteo con `neq` sobre uno de los 5 valores más frecuentes.

Redacciones:

- `¿{cu} {pl} hay que no sean {f}?`
- `Número de {pl} excluyendo los {f}.`

### 21. rango de fechas (peso 4)

Conteo de un mes (`gte` primer día, `lt` primer día del mes siguiente).

Redacciones:

- `¿{cu} {pl} tienen {fn} en {m} de {y}?`
- `Número de {pl} con {fn} en {m} de {y}.`

### 22. agrupación doble (peso 4)

`count` por dos enums en un año, orden por el primero ASC y por conteo DESC.

Redacciones:

- `¿{cu} {pl} hubo por {a} y {b} en {y}?`
- `Número de {pl} por {a} y {b} en {y}.`

### 23. texto empieza por (peso 3)

Conteo con `startsWith` sobre la primera palabra de un valor (3 o más letras).

Redacciones:

- `¿{cu} {pl} hay en {gp} cuyo nombre empieza por «{w}»?`
- `Número de {pl} de {gp} que empiezan por «{w}».`

### 24. paginación (peso 2)

Filas con `offset` igual al límite (10 o 20).

Redacciones:

- `Muestra la segunda página de {k} {pl} {f}.`
- `Dame los {pl} {f} del {a} al {b}.`

### 25. lógica or/not (peso 3)

Conteo con `_or` entre un `eq` y una medida mayor que el doble de su media.

Redacciones:

- `¿{cu} {pl} son {f1} o tienen un valor de «{n}» mayor que {x}?`
- `Número de {pl} {f1} o en los que «{n}» es mayor que {x}.`

### 26. promedio por grupo (peso 4)

`avg` agrupado, orden DESC, con límite 5 o sin límite.

Redacciones:

- `¿Qué {k} {gp} tienen el mayor promedio de {n}?`
- `Los {k} {gp} con mayor promedio de {n}.`
- `Promedio de {n} por {g}, de mayor a menor.`
- `¿Cuál es el promedio de {n} en cada {g}?`

### 27. mínimo y máximo de fecha (peso 1)

`min` y `max` del campo de fecha.

Redacciones:

- `¿Cuál es la primera y la última {fn}?`
- `Fechas mínima y máxima de {fn}.`

### 28. año con el máximo (peso 3)

Año con mayor `sum` o `avg`, límite 1. Omitir si `sin_evolucion`.

Redacciones:

- `¿En qué {tn} se registró el mayor {p} de {n}?`
- `{TN} con el mayor {p} de {n}.`
