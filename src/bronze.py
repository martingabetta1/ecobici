"""Capa bronze: copia fiel de los archivos de data/raw/ en Parquet.

- Todas las filas y columnas del original, con sus nombres originales.
- Todos los valores como texto (dtype=str); sin limpieza ni conversión.
- Tres columnas de metadatos de ingesta: _archivo_origen, _fecha_ingesta, _anio.
"""

import logging
import os
import zipfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src import config

log = logging.getLogger(__name__)

CHUNKSIZE = 500_000

# Lectura "sin interpretar": todo como texto y solo las celdas vacías como nulo.
# Por defecto pandas también convierte a nulo textos como "NA", "null" o "None";
# eso ya sería una limpieza, así que se desactiva (ver DECISIONES.md).
OPCIONES_LECTURA = dict(
    dtype=str,
    keep_default_na=False,
    na_values=[""],
    encoding="utf-8",
)


@contextmanager
def abrir_origen(ruta: Path):
    """Devuelve un objeto legible por pd.read_csv, sea un CSV o un ZIP con un CSV.

    Si es un ZIP se elige con `zipfile` el único .csv que contiene; si hay cero o
    más de uno se corta, porque no sabríamos cuál es el correcto.
    """
    if ruta.suffix.lower() != ".zip":
        yield ruta
        return
    with zipfile.ZipFile(ruta) as z:
        csvs = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(csvs) != 1:
            raise ValueError(f"{ruta.name}: se esperaba 1 CSV dentro del ZIP, hay {csvs}")
        log.debug("  %s -> %s", ruta.name, csvs[0])
        with z.open(csvs[0]) as fh:
            yield fh


def ingestar_archivo(ruta: Path, anio: int, destino: Path) -> int:
    """Copia `ruta` a `destino/anio=<anio>/data.parquet` y devuelve la cantidad de filas.

    Se lee por chunks y se escribe incrementalmente para no cargar en memoria los
    archivos grandes (2019 tiene 6,2 M de filas). Se escribe primero un archivo
    temporal y al final se reemplaza el definitivo: así una re-ejecución siempre
    pisa el resultado anterior (idempotencia) y nunca queda un Parquet a medio
    escribir si el proceso se corta.
    """
    carpeta = destino / f"anio={anio}"
    carpeta.mkdir(parents=True, exist_ok=True)
    final = carpeta / "data.parquet"
    temporal = carpeta / "data.parquet.tmp"

    fecha_ingesta = datetime.now().isoformat(timespec="seconds")
    filas = 0
    writer = None
    try:
        with abrir_origen(ruta) as fuente:
            for chunk in pd.read_csv(fuente, chunksize=CHUNKSIZE, **OPCIONES_LECTURA):
                chunk["_archivo_origen"] = ruta.name
                chunk["_fecha_ingesta"] = fecha_ingesta
                chunk["_anio"] = str(anio)
                if writer is None:
                    # Esquema explícito: todo string, igual en todos los chunks.
                    schema = pa.schema([(c, pa.string()) for c in chunk.columns])
                    writer = pq.ParquetWriter(temporal, schema)
                writer.write_table(pa.Table.from_pandas(chunk, schema=schema, preserve_index=False))
                filas += len(chunk)
    finally:
        if writer is not None:
            writer.close()
    if writer is None:
        raise ValueError(f"{ruta.name}: archivo vacío")

    os.replace(temporal, final)
    return filas


def columnas_originales(ruta: Path) -> list[str]:
    """Encabezado del archivo original, tal como lo interpreta pandas."""
    with abrir_origen(ruta) as fuente:
        return list(pd.read_csv(fuente, nrows=0, **OPCIONES_LECTURA).columns)


def verificar(ruta: Path, anio: int, destino: Path, filas_ingestadas: int, esperadas: int | None) -> None:
    """Controles de la Tarea 2: filas y columnas de bronze contra el original."""
    parquet = destino / f"anio={anio}" / "data.parquet"
    meta = pq.read_metadata(parquet)
    columnas = meta.schema.to_arrow_schema().names

    if meta.num_rows != filas_ingestadas:
        raise AssertionError(f"{parquet}: {meta.num_rows} filas escritas vs {filas_ingestadas} leídas")
    if esperadas is not None and meta.num_rows != esperadas:
        log.warning("  %s: %d filas en bronze, en la Tarea 1 se relevaron %d", ruta.name, meta.num_rows, esperadas)

    esperado = columnas_originales(ruta) + config.COLUMNAS_METADATOS
    if columnas != esperado:
        raise AssertionError(f"{parquet}: columnas {columnas} != {esperado}")


def ejecutar() -> dict[str, dict[int, int]]:
    """Ingesta a bronze de todos los años de recorridos y usuarios."""
    resultado: dict[str, dict[int, int]] = {}
    for dataset, archivos in config.ARCHIVOS_RAW.items():
        destino = config.BRONZE / dataset
        resultado[dataset] = {}
        for anio in config.ANIOS:
            ruta = config.RAW / archivos[anio]
            if not ruta.exists():
                raise FileNotFoundError(f"Falta {ruta}. Ver README.md: dónde colocar los archivos descargados.")
            log.info("bronze/%s %d: leyendo %s", dataset, anio, ruta.name)
            filas = ingestar_archivo(ruta, anio, destino)
            verificar(ruta, anio, destino, filas, config.FILAS_TAREA1[dataset].get(anio))
            log.info("bronze/%s %d: %s filas OK", dataset, anio, f"{filas:,}".replace(",", "."))
            resultado[dataset][anio] = filas
    return resultado
