# Pipeline Ecobici — Bronze / Silver / Gold

Pipeline de datos en Python + pandas sobre los viajes del sistema Ecobici (CABA), años 2016, 2019 y 2024.
UTN FRVM — Ingeniería en Sistemas de Información — Ciencia de Datos.

## Requisitos

- Python 3.14 (probado con 3.14.4). Usa las APIs estables de pandas, así que debería funcionar también con Python ≥ 3.10.
- Librerías (`requirements.txt`): `pandas>=3.0`, `pyarrow>=20`
- Memoria: ~8 GB libres. El archivo de recorridos 2019 tiene 6,2 M de filas; bronze lo procesa por partes.

```bash
python -m venv .venv
source .venv/Scripts/activate      # Windows (Git Bash). En PowerShell: .venv\Scripts\Activate.ps1 · Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## Datos de entrada

Descargar del dataset [Bicicletas Públicas](https://data.buenosaires.gob.ar/dataset/bicicletas-publicas) el archivo de recorridos (ZIP) y el de usuarios (CSV) de cada año. Colocarlos **sin descomprimir ni modificar** en `data/raw/`, con estos nombres (los del portal):

```
data/raw/
├── recorridos-realizados-2016.zip
├── recorridos-realizados-2019.zip
├── recorridos-realizados-2024.zip
├── usuarios-ecobici-2016.csv
├── usuarios_ecobici_2019.csv
└── usuarios_ecobici_2024.csv
```

## Ejecución

```bash
python main.py
```

Corre el pipeline completo en orden (unos 2–3 minutos):

| Paso | Script | Salida |
|---|---|---|
| Bronze | `src/bronze.py` | `data/bronze/{recorridos,usuarios}/anio=<A>/data.parquet`: copia fiel, todo como texto, más metadatos |
| Silver | `src/silver.py` | `data/silver/{viajes,viajes_cuarentena,usuarios,usuarios_cuarentena}/data.parquet` |
| Gold | `src/gold.py` | `data/gold/{dim_fecha,dim_estacion,dim_usuario,fact_viajes}/data.parquet` |
| Reportes | `src/reportes.py` | `data/gold/reportes/*.csv` (5 reportes) |

El pipeline es **idempotente**: cada ejecución reemplaza completas las salidas anteriores. Cada capa verifica sus resultados (conteos, conciliación, esquema, integridad referencial) y corta con error si algo no cierra.

## Estructura

```
├── data/
│   ├── raw/            archivos descargados, sin tocar
│   ├── bronze/
│   ├── silver/
│   └── gold/
│       └── reportes/   los 5 CSV de la Tarea 5
├── src/
│   ├── config.py       rutas, años y nombres de archivo
│   ├── comun.py        escritura idempotente de Parquet y validación de esquema
│   ├── bronze.py
│   ├── silver.py       esquemas canónicos y mapeos por año
│   ├── gold.py
│   └── reportes.py
├── main.py
├── requirements.txt
├── DECISIONES.md       exploración (Tarea 1), mapeos y decisiones tomadas
└── README.md
```

Ver `DECISIONES.md` para las diferencias entre archivos, los mapeos de columnas y de género, los resultados de cada capa y las decisiones no indicadas en el enunciado.
