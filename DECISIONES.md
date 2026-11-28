# DECISIONES

## Tarea 1 — Exploración de los archivos

Relevado con `pd.read_csv(..., dtype=str, nrows=1000)` para estructura y una pasada completa por chunks para conteos, nulos y patrones de formato.

### Recorridos

| Aspecto | 2016 | 2019 | 2024 |
|---|---|---|---|
| Archivo raw | `recorridos-realizados-2016.zip` | `recorridos-realizados-2019.zip` | `recorridos-realizados-2024.zip` |
| Nombre dentro del ZIP | `recorridos-realizados-2016.csv` | `trips_2019.csv` | `badata_ecobici_recorridos_realizados_2024.csv` |
| Separador | `,` | `,` (todos los campos entre comillas) | `,` |
| Encoding / particularidades | UTF-8 | UTF-8; 1ª columna con nombre vacío `""` (índice de R) → pandas la llama `Unnamed: 0` | UTF-8 **con BOM** |
| Columnas (15 / 18 / 17) | `periodo, genero_usuario, fecha_origen_recorrido, id_estacion_origen, nombre_estacion_origen, long_estacion_origen, lat_estacion_origen, domicilio_estacion_origen, duracion_recorrido, fecha_destino_recorrido, id_estacion_destino, nombre_estacion_destino, long_estacion_destino, lat_estacion_destino, domicilio_estacion_destino` | `"", Id_recorrido, duracion_recorrido, fecha_origen_recorrido, id_estacion_origen, nombre_estacion_origen, direccion_estacion_origen, long_estacion_origen, lat_estacion_origen, fecha_destino_recorrido, id_estacion_destino, nombre_estacion_destino, direccion_estacion_destino, long_estacion_destino, lat_estacion_destino, id_usuario, modelo_bicicleta, género` | `id_recorrido, duracion_recorrido, fecha_origen_recorrido, id_estacion_origen, nombre_estacion_origen, direccion_estacion_origen, long_estacion_origen, lat_estacion_origen, fecha_destino_recorrido, id_estacion_destino, nombre_estacion_destino, direccion_estacion_destino, long_estacion_destino, lat_estacion_destino, id_usuario, modelo_bicicleta, genero` |
| ¿Trae id de viaje? | **No** | Sí, `Id_recorrido` con sufijo: `9379BAEcobici` | Sí, `id_recorrido` numérico (`20428222`) |
| Formato fecha y hora | `%Y-%m-%d %H:%M:%S` | `%Y-%m-%d %H:%M:%S` | `%Y-%m-%d %H:%M:%S` |
| ¿Trae duración? ¿Unidad? | Sí, como timedelta de texto: `0 days 00:16:29.000000000` | Sí, segundos con separador de miles: `2,814` = 2814 s (verificado contra las fechas) | Sí, segundos enteros: `568` |
| Id de estación | entero (`11`) | entero con sufijo: `5BAEcobici` | entero (`513`) |
| Nombre de estación | sin prefijo, mayúsc./minúsc. mixtas: `Tribunales` | con prefijo de código: `005 - Plaza Italia` | con prefijo de código: `308 - SAN MARTIN II` (el prefijo **no** coincide con el id) |
| ¿Trae id de usuario? | **No** (solo `genero_usuario` del viaje) | Sí, con sufijo: `6243BAEcobici` | Sí, como float: `992557.0` |
| Nulos relevantes | `fecha_destino_recorrido`: 93.555 (15,7 %) | estación destino (id/nombre/dir/lat): 1.760 vacíos + `long_estacion_destino` con texto `NA`; `género`: 93.571 | `fecha_destino_recorrido`: 3.379; `genero`: 11.946 |
| Duplicados de id | n/a | 0 | 1 `id_recorrido` repetido |
| Rango `fecha_origen` | 2016-01-01 → 2016-12-31 | 2019-02-09 → 2019-12-31 | 2024-01-01 → 2024-12-31 |
| Rango `fecha_destino` | → 2016-12-27 | → **2020-05-17** (viajes > 24 h) | → 2025-01-01 |
| Otras rarezas | — | `long_estacion_destino` trae la latitud y `lat_estacion_destino` trae `"lat,long"` (columnas corridas; no se usan en silver) | — |
| **Cantidad total de filas** | **596.807** | **6.217.004** | **3.559.284** |

### Usuarios

| Aspecto | 2016 | 2019 | 2024 |
|---|---|---|---|
| Archivo raw | `usuarios-ecobici-2016.csv` | `usuarios_ecobici_2019.csv` | `usuarios_ecobici_2024.csv` |
| Separador | `,` | `,` (texto entre comillas) | `,` |
| Encoding | UTF-8, fin de línea CRLF | UTF-8, CRLF | UTF-8 **con BOM**, LF |
| Columnas | `id_usuario, genero_usuario, edad_usuario, fecha_alta, hora_alta` | `ID_usuario, genero_usuario, edad_usuario, fecha_alta, hora_alta` (**ID en mayúsculas**) | `id_usuario, genero_usuario, edad_usuario, fecha_alta, hora_alta` |
| Formato fecha | `%d-%m-%y` (`01-01-16`) | `%Y-%m-%d` | `%Y-%m-%d` |
| Formato hora | 12 h con AM/PM, sin cero inicial: `3:45:19 AM` | `%H:%M:%S` | `%H:%M:%S` |
| Valores de género | `M`, `F` | `MALE`, `FEMALE`, `OTHER`, nulo (857) | `MALE`, `FEMALE`, `OTHER` |
| Edad | 2 dígitos, sin nulos | 765 con texto `NA` (sin comillas); valores de 1 y 3 dígitos | valores de 1, 3 y **4 dígitos** |
| Id de usuario | 6 dígitos, únicos | 2–6 dígitos, únicos | 7 dígitos, únicos |
| Rango `fecha_alta` | 2016-01-01 → 2016-12-31 | 2019-02-16 → 2019-12-31 | 2024-01-01 → 2024-12-31 |
| **Cantidad total de filas** | **39.481** | **83.600** | **197.077** |

> Observación: cada archivo de usuarios contiene solo las **altas de ese año**. Los viajes de 2019/2024 los hacen también usuarios dados de alta otros años, por lo que se espera una cantidad grande de `id_usuario` en `fact_viajes` que no existen en `dim_usuario`.

## Mapeo de columnas (silver)

Definido en `MAPEO_VIAJES` y `MAPEO_USUARIOS` (`src/silver.py`). Las columnas que no figuran se descartan (coordenadas, direcciones, `modelo_bicicleta`, género del viaje, `periodo`, `Unnamed: 0`).

### Viajes

| Canónica | 2016 | 2019 | 2024 | Tratamiento |
|---|---|---|---|---|
| `id_viaje` | — (no existe) | `Id_recorrido` | `id_recorrido` | 2019: se quita el sufijo `BAEcobici`. 2016: se genera `2016-<nº de fila de bronze>` |
| `fecha_hora_inicio` | `fecha_origen_recorrido` | `fecha_origen_recorrido` | `fecha_origen_recorrido` | `%Y-%m-%d %H:%M:%S` en los tres años |
| `fecha_hora_fin` | `fecha_destino_recorrido` | `fecha_destino_recorrido` | `fecha_destino_recorrido` | ídem |
| `duracion_seg` | — (se calcula) | `duracion_recorrido` | `duracion_recorrido` | 2019: se quitan las comas de miles. 2016: `fin - inicio` en segundos |
| `id_estacion_origen` | `id_estacion_origen` | `id_estacion_origen` | `id_estacion_origen` | 2019: se quita `BAEcobici`; a `Int64` |
| `nombre_estacion_origen` | `nombre_estacion_origen` | `nombre_estacion_origen` | `nombre_estacion_origen` | Sin prefijo `NNN - `, sin tildes, mayúsculas, espacios normalizados |
| `id_estacion_destino` | `id_estacion_destino` | `id_estacion_destino` | `id_estacion_destino` | ídem origen |
| `nombre_estacion_destino` | `nombre_estacion_destino` | `nombre_estacion_destino` | `nombre_estacion_destino` | ídem origen |
| `id_usuario` | — (nulo) | `id_usuario` | `id_usuario` | 2019: se quita `BAEcobici`. 2024: se quita el `.0` |
| `anio_fuente` | — | — | — | Año del archivo |

### Usuarios

| Canónica | 2016 | 2019 | 2024 | Tratamiento |
|---|---|---|---|---|
| `id_usuario` | `id_usuario` | `ID_usuario` | `id_usuario` | Texto, sin espacios |
| `genero` | `genero_usuario` | `genero_usuario` | `genero_usuario` | Ver mapeo de género |
| `edad` | `edad_usuario` | `edad_usuario` | `edad_usuario` | `Int64`; `NA` y valores < 16 o > 90 → nulo |
| `fecha_alta` | `fecha_alta` + `hora_alta` | `fecha_alta` + `hora_alta` | `fecha_alta` + `hora_alta` | Se concatenan. 2016: `%d-%m-%y %I:%M:%S %p`; 2019/2024: `%Y-%m-%d %H:%M:%S` |
| `anio_fuente` | — | — | — | Año del archivo |

## Mapeo de valores de género

Valores observados con `value_counts()`: 2016 `M`, `F`; 2019 `MALE`, `FEMALE`, `OTHER`, nulo; 2024 `MALE`, `FEMALE`, `OTHER`. Se compara después de `strip()` + `upper()`. Se agregaron variantes en español por robustez.

| Valor original | Silver |
|---|---|
| `F`, `FEMALE`, `FEMENINO`, `MUJER` | `F` |
| `M`, `MALE`, `MASCULINO`, `HOMBRE` | `M` |
| `OTHER`, `OTRO`, `X` | `OTRO` |
| nulo, vacío o cualquier otro valor | `DESCONOCIDO` |

Resultado: 2016 F 15.474 / M 18.776; 2019 F 24.285 / M 41.107 / OTRO 17.351 / DESCONOCIDO 857; 2024 F 79.310 / M 88.655 / OTRO 29.112.

## Resultado de silver

| Año | Bronze | Silver | Cuarentena | Motivos |
|---|---|---|---|---|
| 2016 | 596.807 | 503.252 | 93.555 | FECHA_INVALIDA 93.555 |
| 2019 | 6.217.004 | 6.207.851 | 9.153 | DURACION_MAYOR_24H 7.393 · ESTACION_NULA 1.760 |
| 2024 | 3.559.284 | 3.555.217 | 4.067 | FECHA_INVALIDA 3.379 · DURACION_MAYOR_24H 687 · DUPLICADO 1 |

Usuarios: 2016 39.481 → 34.250 + 5.231 en cuarentena (DUPLICADO, ver decisión 14); 2019 y 2024 sin rechazos. Edades anuladas por fuera de rango o `NA`: 2019 811, 2024 94.

## Resultado de gold

| Tabla | Filas | Detalle |
|---|---|---|
| `dim_fecha` | 3.288 | Calendario continuo 2016-01-01 → 2024-12-31 |
| `dim_estacion` | 532 | 96 presentes en 2016, 412 en 2019, 395 en 2024; 67 aparecen en los tres años |
| `dim_usuario` | 314.927 | 16-25: 106.906 · 26-35: 104.019 · 36-50: 73.608 · 51+: 29.489 · DESCONOCIDO: 905 |
| `fact_viajes` | 10.266.320 | = filas de `silver/viajes` (503.252 + 6.207.851 + 3.555.217) |

Verificaciones: todo `fecha_key` de `fact_viajes` existe en `dim_fecha` y todo id de estación (origen y destino) existe en `dim_estacion`.

### Viajes con `id_usuario` que no existe en `dim_usuario`

| Año | Viajes con `id_usuario` | Sin match en `dim_usuario` | % | Usuarios distintos sin match |
|---|---|---|---|---|
| 2016 | 0 (el archivo no trae usuario) | — | — | — |
| 2019 | 6.207.851 | 4.410.500 | 71,0 % | 328.513 |
| 2024 | 3.555.217 | 1.710.135 | 48,1 % | 97.704 |

Posible explicación:
- **2024:** el 100 % de los huérfanos tiene un id menor al primer id del archivo de usuarios 2024 (1.083.538). Son usuarios dados de alta antes de 2024, en años cuyos archivos de usuarios no forman parte del ejercicio (2020–2023). El espacio de ids es el mismo: 692.483 viajes de 2024 los hacen usuarios del archivo 2019.
- **2019:** todos los huérfanos caen *dentro* del rango de ids del archivo 2019 (42 → 628.357). Pero ese archivo tiene solo 83.600 usuarios para un rango de 628.316 ids posibles, es decir, un 13 %. El archivo publicado de usuarios 2019 está incompleto. Una hipótesis consistente con la decisión 14 (el sistema reinició la numeración en febrero de 2019) es que los usuarios migrados del sistema anterior recibieron ids nuevos pero no figuran como altas de 2019.

Consecuencia: el reporte 3 (duración por rango etario y género) se calcula solo con los viajes cuyo usuario está en `dim_usuario`, unos 3,6 M de 10,3 M.

## Reportes (Tarea 5)

Generados en `data/gold/reportes/` por `src/reportes.py`. Del 1 al 4 salen solo de gold; el 5 es la excepción indicada en el enunciado (bronze / silver / cuarentena).

| Reporte | Filas | Fuente |
|---|---|---|
| `viajes_por_mes.csv` | 35 | `fact_viajes` ⋈ `dim_fecha` |
| `top10_estaciones_por_anio.csv` | 30 | `fact_viajes` ⋈ `dim_fecha` ⋈ `dim_estacion` (estación de origen) |
| `duracion_por_rango_y_genero.csv` | 20 | `fact_viajes` ⋈ `dim_usuario` (inner join: 3.642.433 viajes) |
| `viajes_circulares.csv` | 3 | `fact_viajes` ⋈ `dim_fecha` |
| `calidad_por_anio.csv` | 3 | bronze, `silver/viajes`, `silver/viajes_cuarentena` |

Controles: `viajes_por_mes` y `viajes_circulares` suman el total de `fact_viajes`; en `calidad_por_anio`, bronze = silver + cuarentena y silver = `fact_viajes`.

### ¿Cambian las 10 estaciones más usadas de un año a otro?

Sí, bastante:
- Solo **PACIFICO, CONGRESO y PLAZA ITALIA** están en el top 10 de los tres años. PACIFICO es la única que está entre las tres primeras en todos.
- **2016** es un sistema chico (96 estaciones) y el top lo forman estaciones céntricas y de Palermo/Recoleta: PARQUE LAS HERAS, RETIRO, PACIFICO, CONGRESO.
- **2019 y 2024** los encabeza **CONSTITUCION**, que no figuraba en 2016. Comparten 5 estaciones: CONSTITUCION, PACIFICO, PLAZA ITALIA, CONGRESO y RETIRO II.
- En 2024 entran al top estaciones que no estaban en los rankings anteriores: PLAZA DE LA SHOA (3ª), JULIETA LANTERI, BARRANCAS DE BELGRANO y HOSPITAL DE CLINICAS. FACULTAD DE DERECHO (5ª) ya era top 10 en 2016 con el id 1, pero en 2024 tiene otro id (202).
- **Volumen:** la estación líder de 2019 (86.798 viajes) casi duplica a la de 2024 (38.213). Coincide con la caída del total de viajes: 6,2 M en 2019 contra 3,6 M en 2024.

> Atención al leer 2016: los puestos 7 y 8 aparecen como `ERRONEA` y `KP1808000368`. Son los ids 1 y 10, que en 2016 se llamaban `FACULTAD DE DERECHO` y `PUERTO MADERO - UCA`. Como `dim_estacion` guarda el nombre del año más reciente (regla del enunciado) y esos ids se reasignaron en 2019, el reporte muestra el nombre nuevo (ver decisión 24).

## Decisiones no indicadas en el enunciado

| # | Decisión | Justificación |
|---|---|---|
| 1 | El ZIP contenedor `DatosEcobici.zip` entregado por la cátedra se extrajo una sola vez en `data/raw/`; los ZIP y CSV internos quedan sin tocar. | Son los archivos originales tal como los publica el portal; el contenedor es solo empaquetado. |
| 2 | En bronze 2019 la primera columna conserva el nombre que le asigna pandas (`Unnamed: 0`), ya que en el origen el encabezado es vacío. | Es el nombre que `pd.read_csv` asigna a un encabezado vacío; no se renombra en bronze (renombrar es tarea de silver). |
| 3 | Bronze lee con `keep_default_na=False, na_values=[""]`: solo la celda vacía es nulo; textos como `NA`, `null` o `None` se guardan literales. | Con los valores por defecto pandas convierte `"NA"` en nulo, lo que ya es interpretar el dato. Caso real: los CSV de 2019 (exportados desde R) escriben `NA` sin comillas en `edad_usuario` (765 filas) y en `long_estacion_destino` (1.760). En bronze quedan como texto `"NA"`; silver los convierte a nulo. |
| 4 | Bronze se lee por chunks de 500.000 filas y se escribe incrementalmente con `pyarrow.ParquetWriter`, con esquema explícito todo `string`. | El CSV de 2019 pesa 1,9 GB (6,2 M filas); cargarlo entero con todo como texto no entra cómodo en 15 GB de RAM. El esquema explícito evita que un chunk con una columna toda nula cambie el tipo. |
| 5 | Cada Parquet se escribe primero como `data.parquet.tmp` y después se reemplaza el definitivo con `os.replace`. | Idempotencia: una re-ejecución siempre pisa el archivo anterior; y si el proceso se corta no queda un Parquet a medio escribir. |
| 6 | `_archivo_origen` guarda el nombre del archivo de `data/raw/` (el ZIP, no el CSV interno); `_fecha_ingesta` es una sola marca por archivo y por ejecución. | Sigue el ejemplo del enunciado e identifica el archivo descargado. El CSV interno de cada ZIP queda documentado en la tabla de la Tarea 1. |
| 7 | La verificación de bronze corta el pipeline si las columnas no son las originales + 3 metadatos o si las filas escritas difieren de las leídas; si difieren de las relevadas en la Tarea 1 solo emite un warning. | Lo primero es un error del pipeline; lo segundo puede ser un archivo nuevo publicado por la fuente, que no debería impedir la ejecución. |
| 8 | En 2016 `duracion_seg` se calcula como `fecha_hora_fin - fecha_hora_inicio`; se ignora `duracion_recorrido`. | El enunciado lo pide cuando la duración viene en otra unidad (2016 la trae como timedelta de texto). Además, la duración informada **no coincide** con las fechas: solo el 0,1 % difiere en 1 s o menos; la diferencia mediana es −195 s y llega a ±10.000 s. En 2019 y 2024 coincide exactamente con las fechas, por eso ahí se usa la columna original. |
| 9 | Los 93.555 viajes de 2016 sin `fecha_destino_recorrido` van a cuarentena (`FECHA_INVALIDA`) y no se reconstruye el fin como inicio + duración. | Se aplica la regla del enunciado. Reconstruir el fin requeriría confiar en la duración informada, que según la decisión 8 no es consistente con las fechas. |
| 10 | En 2016, `id_viaje` se genera como `"2016-<n>"`, con `n` el número de fila (base 1) en bronze. | El archivo no trae id. Bronze conserva el orden del original, así que el id es siempre el mismo (idempotente). El prefijo evita choques: los ids de 2019 van de 10 a 6,8 M y los de 2024 de 20,2 M a 24,5 M, sin superposición. |
| 11 | Los ids de estación son la clave entre años; el prefijo numérico del nombre (`308 - SAN MARTIN II`) se descarta. | El prefijo coincide con el id solo en el 38 % de 2019 y el 31 % de 2024. Con el id: de los 278 ids presentes en 2019 y 2024, 273 tienen el mismo nombre normalizado. Algunos ids cambian de estación entre 2016 y 2019 (p. ej. 10: `PUERTO MADERO - UCA` → `KP1808000368`); según el enunciado, gold se queda con el nombre del año más reciente. |
| 12 | La normalización de nombres de estación además quita las tildes. | 2016 escribe `Pacífico`, `Plaza San Martín`; 2019 `PACIFICO`, `PLAZA SAN MARTIN`. Sin quitar tildes, la misma estación quedaría con dos nombres. |
| 13 | La regla `DUPLICADO` se evalúa solo entre las filas que pasaron las reglas 1 a 4; ante un duplicado se conserva la primera aparición (orden 2016 → 2019 → 2024 y orden de fila). | Si la primera copia de un id fuera inválida (por ejemplo, sin fecha), la otra copia, que es válida, igual llega a silver. En los datos actuales hay un solo caso (2024, id 22425357, dos filas idénticas). |
| 14 | Usuarios: se aplica la regla literal (id no nulo, sin duplicados, gana la `fecha_alta` más reciente). Los rechazados no se borran: van a `silver/usuarios_cuarentena` con `motivo` (`ID_NULO` / `DUPLICADO`). Hay 5.231 usuarios de 2016 en cuarentena porque su id coincide con un usuario de 2019. | **Son personas distintas**: en febrero de 2019 el sistema reinició la numeración de usuarios (el id 42 se dio de alta el 2019-02-16). Entre los 5.231 pares, el género coincide solo en el 39 % y la diferencia de edad no se parece a los 3 años esperados (mediana 1, desvío 16). Se mantiene la regla del enunciado y se documenta. No afecta los joins: los viajes de 2016 no traen `id_usuario`. |
| 15 | Silver de usuarios: una `fecha_alta` que no se pueda interpretar no es motivo de rechazo (queda `NaT`). | El enunciado no lo pide como regla. En los datos actuales no hay ningún caso. |
| 16 | Los viajes con `duracion_seg = 0` (34.239, casi todos de 2024) se consideran válidos. | No violan ninguna regla del enunciado (fin igual a inicio no es fin anterior a inicio). Probablemente sean retiros cancelados; se dejan para que el análisis decida. |
| 17 | Silver se guarda como `data/silver/<tabla>/data.parquet`, un archivo por tabla con todos los años juntos; se escribe a un temporal y se reemplaza. | Mismo criterio de idempotencia que bronze. No se particiona por año para no alterar el tipo de `anio_fuente` al leer. |
| 18 | `dim_fecha` cubre de forma continua desde el primer hasta el último día de inicio de un viaje (2016-01-01 → 2024-12-31), incluidos 2017–2018 y los días sin viajes. | Una dimensión de fecha es un calendario: incluir todos los días permite detectar huecos (días sin viajes) y no depende de qué datos haya. |
| 19 | `dia_semana` sale de un diccionario propio (`lunes` … `domingo`, con tildes) y no de `strftime("%A")`. | `strftime` depende del idioma configurado en la máquina; así el resultado es siempre el mismo. |
| 20 | En `dim_estacion`, si en el año más reciente una estación tuviera más de un nombre, se elige el más frecuente (contando orígenes y destinos). | El enunciado no define el desempate. En los datos actuales no ocurre: cada id tiene un único nombre por año. |
| 21 | `fecha_key` y `hora_inicio` salen de `fecha_hora_inicio`; `duracion_min = round(duracion_seg / 60, 1)`; `es_circular = id_estacion_origen == id_estacion_destino`. | Lo indica el enunciado. Se usa el id (no el nombre) para que un cambio de nombre no afecte. |
| 22 | Las claves de `dim_fecha`, `dim_estacion` y `dim_usuario` se validan como únicas y no nulas antes de guardar gold. | Garantiza que los joins de los reportes no dupliquen viajes. |
| 23 | En los reportes, el año es el de la fecha de inicio del viaje (`dim_fecha.anio`). | Así lo permite el modelo estrella, sin volver a silver. Se verificó que coincide en el 100 % de los casos con el año del archivo (`anio_fuente`). |
| 24 | En `top10_estaciones_por_anio`, a igual cantidad de viajes desempata el id de estación más bajo. El nombre sale de `dim_estacion`, o sea, el nombre más reciente. | El desempate hace que el ranking sea estable entre ejecuciones. El nombre respeta la regla del enunciado para `dim_estacion`, con la limitación descripta arriba para los ids reasignados entre 2016 y 2019. |
| 25 | `duracion_por_rango_y_genero` usa un inner join con `dim_usuario`: entran solo los viajes con usuario identificado (3.642.433 de 10.266.320). | Sin usuario no hay rango etario ni género que asignar. Los viajes de 2016 no tienen usuario y los huérfanos de 2019/2024 no tienen datos (ver "Viajes con `id_usuario` que no existe en `dim_usuario`"). Agregarlos como DESCONOCIDO mezclaría "usuario sin dato de edad" con "usuario inexistente". |
| 26 | Redondeos: `duracion_promedio_min` y `porcentaje_circulares` a 1 decimal; `porcentaje_cuarentena` a 2 decimales. | Siguen el formato de los ejemplos del enunciado (21.4; 8.0; 0.34). |
