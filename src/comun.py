"""Utilidades compartidas entre capas: escritura idempotente y validación de esquema."""

import os
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq


def guardar_parquet(df: pd.DataFrame, carpeta: Path) -> Path:
    """Escribe `df` en `carpeta/data.parquet` reemplazando lo que hubiera.

    Se escribe a un temporal y se reemplaza al final: re-ejecutar siempre pisa el
    resultado anterior y nunca queda un archivo a medio escribir.
    """
    carpeta.mkdir(parents=True, exist_ok=True)
    final = carpeta / "data.parquet"
    temporal = carpeta / "data.parquet.tmp"
    df.to_parquet(temporal, index=False)
    os.replace(temporal, final)
    return final


def leer_parquet(carpeta: Path, columnas: list[str] | None = None) -> pd.DataFrame:
    return pd.read_parquet(carpeta / "data.parquet", columns=columnas)


def filas_parquet(carpeta: Path) -> int:
    """Cantidad de filas leyendo solo los metadatos del archivo."""
    return pq.read_metadata(carpeta / "data.parquet").num_rows


def validar_esquema(df: pd.DataFrame, esquema: dict[str, str], nombre: str) -> None:
    """Corta si las columnas (y su orden) o los tipos no son exactamente los esperados."""
    if list(df.columns) != list(esquema):
        raise AssertionError(f"{nombre}: columnas {list(df.columns)} != {list(esquema)}")
    distintos = {c: str(df[c].dtype) for c, t in esquema.items() if str(df[c].dtype) != t}
    if distintos:
        raise AssertionError(f"{nombre}: tipos distintos a los esperados {distintos} (esperado {esquema})")
