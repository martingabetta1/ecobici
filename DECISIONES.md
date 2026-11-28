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

_Se completa en la Tarea 3._

## Mapeo de valores de género

_Se completa en la Tarea 3._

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
