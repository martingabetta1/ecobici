"""Tarea 5: reportes en CSV, construidos a partir de las tablas gold.

La única excepción es `calidad_por_anio.csv`, que por definición compara los
conteos de bronze, silver y cuarentena.
"""

import logging

import pandas as pd

from src import config
from src.comun import filas_parquet, leer_parquet
from src.gold import RANGOS_ETARIOS

log = logging.getLogger(__name__)

ORDEN_RANGOS = [r[2] for r in RANGOS_ETARIOS] + ["DESCONOCIDO"]
ORDEN_GENEROS = ["F", "M", "OTRO", "DESCONOCIDO"]


def _viajes_con_anio(columnas: list[str]) -> pd.DataFrame:
    """fact_viajes con el año y el mes del viaje, tomados de dim_fecha."""
    fact = leer_parquet(config.GOLD / "fact_viajes", columnas=["fecha_key", *columnas])
    dim_fecha = leer_parquet(config.GOLD / "dim_fecha", columnas=["fecha_key", "anio", "mes"])
    return fact.merge(dim_fecha, on="fecha_key", how="inner", validate="many_to_one")


def viajes_por_mes() -> pd.DataFrame:
    viajes = _viajes_con_anio([])
    return (
        viajes.groupby(["anio", "mes"]).size().rename("cantidad_viajes").reset_index()
        .sort_values(["anio", "mes"], ignore_index=True)
    )


def top10_estaciones_por_anio(n: int = 10) -> pd.DataFrame:
    viajes = _viajes_con_anio(["id_estacion_origen"])
    conteo = viajes.groupby(["anio", "id_estacion_origen"]).size().rename("cantidad_viajes").reset_index()
    # A igual cantidad de viajes desempata el id más bajo, para que el ranking sea estable.
    conteo = conteo.sort_values(["anio", "cantidad_viajes", "id_estacion_origen"], ascending=[True, False, True])
    conteo["ranking"] = conteo.groupby("anio").cumcount() + 1
    top = conteo[conteo["ranking"] <= n]

    dim_estacion = leer_parquet(config.GOLD / "dim_estacion", columnas=["id_estacion", "nombre_estacion"])
    top = top.merge(dim_estacion, left_on="id_estacion_origen", right_on="id_estacion", how="left", validate="many_to_one")
    return top[["anio", "ranking", "nombre_estacion", "cantidad_viajes"]].reset_index(drop=True)


def duracion_por_rango_y_genero() -> pd.DataFrame:
    """Solo viajes cuyo usuario está en dim_usuario (inner join, ver DECISIONES.md)."""
    fact = leer_parquet(config.GOLD / "fact_viajes", columnas=["id_usuario", "duracion_min"])
    dim_usuario = leer_parquet(config.GOLD / "dim_usuario", columnas=["id_usuario", "rango_etario", "genero"])
    viajes = fact.merge(dim_usuario, on="id_usuario", how="inner", validate="many_to_one")
    rep = (
        viajes.groupby(["rango_etario", "genero"])
        .agg(cantidad_viajes=("duracion_min", "size"), duracion_promedio_min=("duracion_min", "mean"))
        .reset_index()
    )
    rep["duracion_promedio_min"] = rep["duracion_promedio_min"].round(1)
    rep["rango_etario"] = pd.Categorical(rep["rango_etario"], ORDEN_RANGOS, ordered=True)
    rep["genero"] = pd.Categorical(rep["genero"], ORDEN_GENEROS, ordered=True)
    rep = rep.sort_values(["rango_etario", "genero"], ignore_index=True)
    rep["rango_etario"] = rep["rango_etario"].astype("string")
    rep["genero"] = rep["genero"].astype("string")
    return rep


def viajes_circulares() -> pd.DataFrame:
    viajes = _viajes_con_anio(["es_circular"])
    rep = (
        viajes.groupby("anio")
        .agg(total_viajes=("es_circular", "size"), viajes_circulares=("es_circular", "sum"))
        .reset_index()
    )
    rep["porcentaje_circulares"] = (100 * rep["viajes_circulares"] / rep["total_viajes"]).round(1)
    return rep


def calidad_por_anio() -> pd.DataFrame:
    """Excepción a la regla de usar solo gold: compara bronze, silver y cuarentena."""
    silver = leer_parquet(config.SILVER / "viajes", columnas=["anio_fuente"])["anio_fuente"].value_counts()
    cuarentena = leer_parquet(config.SILVER / "viajes_cuarentena", columnas=["anio_fuente"])["anio_fuente"].value_counts()
    filas = []
    for anio in config.ANIOS:
        b = filas_parquet(config.BRONZE / "recorridos" / f"anio={anio}")
        filas.append({
            "anio": anio,
            "filas_bronze": b,
            "filas_silver": int(silver.get(anio, 0)),
            "filas_cuarentena": int(cuarentena.get(anio, 0)),
            "porcentaje_cuarentena": round(100 * int(cuarentena.get(anio, 0)) / b, 2),
        })
    return pd.DataFrame(filas)


REPORTES = {
    "viajes_por_mes.csv": viajes_por_mes,
    "top10_estaciones_por_anio.csv": top10_estaciones_por_anio,
    "duracion_por_rango_y_genero.csv": duracion_por_rango_y_genero,
    "viajes_circulares.csv": viajes_circulares,
    "calidad_por_anio.csv": calidad_por_anio,
}


def verificar(reportes: dict[str, pd.DataFrame]) -> None:
    """Controles cruzados entre reportes y gold."""
    total_fact = filas_parquet(config.GOLD / "fact_viajes")
    if reportes["viajes_por_mes.csv"]["cantidad_viajes"].sum() != total_fact:
        raise AssertionError("viajes_por_mes no suma el total de fact_viajes")
    if reportes["viajes_circulares.csv"]["total_viajes"].sum() != total_fact:
        raise AssertionError("viajes_circulares no suma el total de fact_viajes")
    calidad = reportes["calidad_por_anio.csv"]
    if (calidad["filas_bronze"] != calidad["filas_silver"] + calidad["filas_cuarentena"]).any():
        raise AssertionError("calidad_por_anio: bronze != silver + cuarentena")
    if calidad["filas_silver"].sum() != total_fact:
        raise AssertionError("calidad_por_anio: silver no coincide con fact_viajes")
    top = reportes["top10_estaciones_por_anio.csv"]
    if top["nombre_estacion"].isna().any():
        raise AssertionError("top10_estaciones_por_anio: estación sin nombre en dim_estacion")


def ejecutar() -> None:
    config.REPORTES.mkdir(parents=True, exist_ok=True)
    reportes = {nombre: funcion() for nombre, funcion in REPORTES.items()}
    verificar(reportes)
    for nombre, df in reportes.items():
        # to_csv reemplaza el archivo completo en cada ejecución (idempotente).
        df.to_csv(config.REPORTES / nombre, index=False, encoding="utf-8")
        log.info("reportes/%s: %d filas", nombre, len(df))
