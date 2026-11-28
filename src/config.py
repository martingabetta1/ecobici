"""Configuración compartida del pipeline: rutas, años y archivos de origen."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

DATA = RAIZ / "data"
RAW = DATA / "raw"
BRONZE = DATA / "bronze"
SILVER = DATA / "silver"
GOLD = DATA / "gold"
REPORTES = GOLD / "reportes"

ANIOS = [2016, 2019, 2024]

# Nombre de cada archivo tal como se descarga del portal (data/raw/).
ARCHIVOS_RAW = {
    "recorridos": {
        2016: "recorridos-realizados-2016.zip",
        2019: "recorridos-realizados-2019.zip",
        2024: "recorridos-realizados-2024.zip",
    },
    "usuarios": {
        2016: "usuarios-ecobici-2016.csv",
        2019: "usuarios_ecobici_2019.csv",
        2024: "usuarios_ecobici_2024.csv",
    },
}

# Cantidad de filas de cada archivo original, relevada en la Tarea 1.
# Se usa solo para verificar la ingesta a bronze.
FILAS_TAREA1 = {
    "recorridos": {2016: 596_807, 2019: 6_217_004, 2024: 3_559_284},
    "usuarios": {2016: 39_481, 2019: 83_600, 2024: 197_077},
}

COLUMNAS_METADATOS = ["_archivo_origen", "_fecha_ingesta", "_anio"]
