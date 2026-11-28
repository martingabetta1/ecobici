# Plan de resolución — Pipeline Ecobici (Bronze / Silver / Gold)

Entorno: Python 3.14, pandas 3.1, pyarrow 26, 15 GB RAM. El archivo 2019 tiene 6,2 M filas (1,9 GB descomprimido): todo lo que lo lea completo debe ir por chunks o leyendo solo las columnas necesarias.

## Estructura

```
ecobici/
├── data/{raw,bronze,silver,gold/reportes}/
├── src/
│   ├── config.py      rutas, años, archivos por año, esquemas canónicos
│   ├── bronze.py
│   ├── silver.py
│   ├── gold.py
│   └── reportes.py
├── main.py            corre bronze → silver → gold → reportes
├── requirements.txt
├── README.md
└── DECISIONES.md
```

## Tarea 1 — Exploración ✅
Tabla completa en `DECISIONES.md`. Diferencias principales que condicionan silver:

| Problema | Dónde | Tratamiento en silver |
|---|---|---|
| Sin `id_viaje` | rec. 2016 | Generar id determinístico `"2016-<nº de fila>"` (orden estable de bronze → idempotente) |
| Sin `id_usuario` | rec. 2016 | `id_usuario` = nulo |
| Sufijo `BAEcobici` en ids | rec. 2019 (viaje, estaciones, usuario) | Quitar sufijo con regex antes de convertir |
| `id_usuario` como float `992557.0` | rec. 2024 | Quitar `.0` |
| Duración `0 days 00:16:29` | rec. 2016 | `pd.to_timedelta(...).dt.total_seconds()` |
| Duración con separador de miles `2,814` | rec. 2019 | Quitar comas → Int64 |
| Prefijo `NNN - ` en nombre de estación | rec. 2019/2024 | Quitar prefijo + trim + upper + colapsar espacios |
| BOM en encabezado | rec./usu. 2024 | Ninguno: `pd.read_csv` lo descarta automáticamente (verificado) |
| Texto `NA` como faltante (bronze lo conserva) | usu. 2019 `edad_usuario`, rec. 2019 `long_estacion_destino` | Tratar `"NA"` como nulo al convertir (`to_numeric(errors="coerce")` ya lo resuelve) |
| `ID_usuario` en mayúscula | usu. 2019 | Mapeo de columnas por año |
| Fecha `dd-mm-yy` + hora 12 h AM/PM | usu. 2016 | Concatenar fecha + hora y parsear con `%d-%m-%y %I:%M:%S %p` |
| Géneros `M/F` vs `MALE/FEMALE/OTHER`, nulos | usuarios | Diccionario → `F/M/OTRO/DESCONOCIDO` |
| Edades de 1, 3 y 4 dígitos | usu. 2019/2024 | < 16 o > 90 → nulo |
| `fecha_destino` nula (93.555 en 2016) | rec. 2016/2024 | Cuarentena `FECHA_INVALIDA` (ver decisión abierta) |
| Estación destino nula (1.760) | rec. 2019 | Cuarentena `ESTACION_NULA` |
| Viajes > 24 h (destino hasta 2020-05) | rec. 2019 | Cuarentena `DURACION_MAYOR_24H` |
| 1 `id_recorrido` duplicado | rec. 2024 | Cuarentena `DUPLICADO` |

## Tarea 2 — Bronze (`src/bronze.py`) ✅
1. `ingestar_recorridos(anio)`: abrir el ZIP con `zipfile`, elegir el único `.csv`, leer con `dtype=str` **por chunks** (500k filas) y escribir con `pyarrow.parquet.ParquetWriter` a `data/bronze/recorridos/anio=<A>/data.parquet` (archivo temporal + rename atómico → idempotente y sin parquets a medio escribir).
2. `ingestar_usuarios(anio)`: mismo esquema, archivo CSV directo.
3. Metadatos: `_archivo_origen` (nombre del archivo raw), `_fecha_ingesta` (ISO, segundos), `_anio`.
4. Verificar: filas bronze == filas raw de la Tarea 1; columnas = originales + 3; correr dos veces → mismo conteo.
5. Opcional: saltear la ingesta si el parquet existe y es más nuevo que el raw (acelera re-ejecuciones sin romper idempotencia).

## Tarea 3 — Silver (`src/silver.py`) ✅
1. `config.py`: `ESQUEMA_VIAJES`, `ESQUEMA_USUARIOS` (dict columna → dtype) y `MAPEO_VIAJES` / `MAPEO_USUARIOS` por año.
2. Por año (leyendo de bronze solo las columnas del mapeo): `renombrar` → `limpiar_ids` → `convertir_tipos` (fechas con `format=` explícito y `errors="coerce"`, ids `Int64`, duración) → `normalizar_estaciones` → agregar `anio_fuente`.
3. **Explorar antes de codificar** (paso de verificación): ¿los ids de estación son consistentes entre años? En 2024 el prefijo del nombre (`308`) no coincide con el id (`513`). Comparar id↔nombre entre años para decidir cómo construir `dim_estacion`; documentar en DECISIONES.
4. Concatenar años → `aplicar_calidad` con las 5 reglas en orden (primer motivo gana; `DUPLICADO` con `duplicated(keep="first")` sobre los que pasaron las reglas previas o sobre todos — definir y documentar).
5. Usuarios: mapeo, parseo de fecha+hora, género, edades fuera de rango → nulo, descartar `id_usuario` nulo y deduplicar quedándose con el `fecha_alta` más reciente.
6. `validar_esquema(df, esquema)` antes de guardar. Guardar `silver/viajes`, `silver/viajes_cuarentena` (con `motivo`), `silver/usuarios`.
7. Verificar: conciliación bronze = silver + cuarentena por año; `id_viaje` único.

## Tarea 4 — Gold (`src/gold.py`) ✅
- `dim_fecha`: calendario continuo min→max de `fecha_hora_inicio`; `fecha_key` AAAAMMDD, día de la semana en español (diccionario propio, no depender del locale), `es_fin_de_semana`.
- `dim_estacion`: unión origen+destino; nombre del año más reciente; `primer_anio`/`ultimo_anio`.
- `dim_usuario`: + `rango_etario` (16-25, 26-35, 36-50, 51+, DESCONOCIDO) y `anio_alta`.
- `fact_viajes`: `fecha_key`, `hora_inicio`, `duracion_min` (1 decimal), `es_circular`.
- Verificar: filas fact == silver; integridad referencial fecha/estación; contar `id_usuario` huérfanos y anotarlos.

## Tarea 5 — Reportes (`src/reportes.py`, solo desde gold) ✅
1. `viajes_por_mes.csv` — fact ⋈ dim_fecha, group by anio, mes.
2. `top10_estaciones_por_anio.csv` — fact ⋈ dim_estacion (origen), rank por año.
3. `duracion_por_rango_y_genero.csv` — fact ⋈ dim_usuario (inner; 2016 no aporta por no tener usuario).
4. `viajes_circulares.csv` — por año.
5. `calidad_por_anio.csv` — conteos bronze / silver / cuarentena (excepción permitida).

## Entregables
- `README.md` (versión de Python, `pip install -r requirements.txt`, dónde poner los raw, `python main.py`).
- `DECISIONES.md` (tabla Tarea 1, mapeos, decisiones).
- 5 CSV en `data/gold/reportes/` versionados; el resto de `data/` ignorado por git.

## Decisiones abiertas (a confirmar)
1. **2016 sin `fecha_destino` (15,7 %)**: aplicar la regla tal cual (cuarentena `FECHA_INVALIDA`) o reconstruir `fin = inicio + duración` en silver. Recomendación: aplicar la regla tal cual y documentar que serían recuperables.
2. **Ids de 2016**: id sintético `2016-<fila>` en silver.
