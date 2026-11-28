"""Capa gold: modelo estrella listo para el negocio, construido solo desde silver.

- dim_fecha:    un día por fila, para todo el período cubierto por los viajes.
- dim_estacion: una estación por fila (orígenes y destinos), nombre más reciente.
- dim_usuario:  un usuario por fila, con rango etario y año de alta.
- fact_viajes:  un viaje válido de silver por fila.

Se usan los ids naturales como claves (sin claves sustitutas). Acá no hay lógica
de limpieza: eso pertenece a silver.
"""

import logging

import pandas as pd

from src import config
from src.comun import guardar_parquet, leer_parquet, validar_esquema

log = logging.getLogger(__name__)

ESQUEMA_DIM_FECHA = {
    "fecha_key": "Int64",
    "fecha": "datetime64[ns]",
    "anio": "Int64",
    "mes": "Int64",
    "dia": "Int64",
    "dia_semana": "string",
    "es_fin_de_semana": "bool",
}
ESQUEMA_DIM_ESTACION = {
    "id_estacion": "Int64",
    "nombre_estacion": "string",
    "primer_anio": "Int64",
    "ultimo_anio": "Int64",
}
ESQUEMA_DIM_USUARIO = {
    "id_usuario": "string",
    "genero": "string",
    "edad": "Int64",
    "rango_etario": "string",
    "anio_alta": "Int64",
}
ESQUEMA_FACT_VIAJES = {
    "id_viaje": "string",
    "fecha_key": "Int64",
    "hora_inicio": "Int64",
    "id_estacion_origen": "Int64",
    "id_estacion_destino": "Int64",
    "id_usuario": "string",
    "duracion_min": "float64",
    "es_circular": "bool",
}

# Por número de día (lunes = 0). Un diccionario propio en vez de strftime("%A")
# para no depender del idioma configurado en la máquina.
DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

# (límite inferior, límite superior, etiqueta); silver ya garantiza 16 <= edad <= 90.
RANGOS_ETARIOS = [(16, 25, "16-25"), (26, 35, "26-35"), (36, 50, "36-50"), (51, None, "51+")]


def a_fecha_key(fechas: pd.Series) -> pd.Series:
    """datetime -> entero AAAAMMDD (2019-03-15 -> 20190315)."""
    return (fechas.dt.year * 10_000 + fechas.dt.month * 100 + fechas.dt.day).astype("Int64")


# --------------------------------------------------------------------------
# Dimensiones
# --------------------------------------------------------------------------


def construir_dim_fecha(viajes: pd.DataFrame) -> pd.DataFrame:
    """Calendario continuo desde el primer hasta el último día de inicio de un viaje.

    Incluye los días sin viajes (por ejemplo, los años 2017-2018 que no están en
    los datos), para que la dimensión sea un calendario completo.
    """
    inicio = viajes["fecha_hora_inicio"].min().normalize()
    fin = viajes["fecha_hora_inicio"].max().normalize()
    fechas = pd.Series(pd.date_range(inicio, fin, freq="D"), name="fecha").astype("datetime64[ns]")

    dim = pd.DataFrame({"fecha_key": a_fecha_key(fechas), "fecha": fechas})
    dim["anio"] = fechas.dt.year.astype("Int64")
    dim["mes"] = fechas.dt.month.astype("Int64")
    dim["dia"] = fechas.dt.day.astype("Int64")
    dim["dia_semana"] = fechas.dt.dayofweek.map(dict(enumerate(DIAS_SEMANA))).astype("string")
    dim["es_fin_de_semana"] = fechas.dt.dayofweek >= 5
    return dim[list(ESQUEMA_DIM_FECHA)]


def construir_dim_estacion(viajes: pd.DataFrame) -> pd.DataFrame:
    """Una fila por estación, juntando las de origen y las de destino.

    Si una estación aparece con distintos nombres en distintos años, se queda el
    nombre del año más reciente (a igual año, el nombre más frecuente).
    """
    partes = []
    for lado in ("origen", "destino"):
        p = viajes.groupby(
            [f"id_estacion_{lado}", f"nombre_estacion_{lado}", "anio_fuente"], dropna=False, observed=True
        ).size()
        p.index.names = ["id_estacion", "nombre_estacion", "anio"]
        partes.append(p)
    conteo = pd.concat(partes).groupby(level=[0, 1, 2], dropna=False).sum().rename("viajes").reset_index()

    anios = conteo.groupby("id_estacion")["anio"].agg(primer_anio="min", ultimo_anio="max")
    nombre = (
        conteo.sort_values(["id_estacion", "anio", "viajes"], ascending=[True, False, False])
        .drop_duplicates("id_estacion")
        .set_index("id_estacion")["nombre_estacion"]
    )
    dim = anios.join(nombre).reset_index()
    dim["id_estacion"] = dim["id_estacion"].astype("Int64")
    dim["nombre_estacion"] = dim["nombre_estacion"].astype("string")
    dim["primer_anio"] = dim["primer_anio"].astype("Int64")
    dim["ultimo_anio"] = dim["ultimo_anio"].astype("Int64")
    return dim[list(ESQUEMA_DIM_ESTACION)].sort_values("id_estacion", ignore_index=True)


def rango_etario(edad: pd.Series) -> pd.Series:
    rango = pd.Series("DESCONOCIDO", index=edad.index, dtype="string")
    for desde, hasta, etiqueta in RANGOS_ETARIOS:
        en_rango = edad >= desde if hasta is None else edad.between(desde, hasta)
        rango = rango.mask(en_rango.fillna(False), etiqueta)
    return rango


def construir_dim_usuario(usuarios: pd.DataFrame) -> pd.DataFrame:
    dim = usuarios[["id_usuario", "genero", "edad"]].copy()
    dim["rango_etario"] = rango_etario(dim["edad"])
    dim["anio_alta"] = usuarios["fecha_alta"].dt.year.astype("Int64")
    return dim[list(ESQUEMA_DIM_USUARIO)]


# --------------------------------------------------------------------------
# Hechos
# --------------------------------------------------------------------------


def construir_fact_viajes(viajes: pd.DataFrame) -> pd.DataFrame:
    fact = pd.DataFrame({"id_viaje": viajes["id_viaje"]})
    fact["fecha_key"] = a_fecha_key(viajes["fecha_hora_inicio"])
    fact["hora_inicio"] = viajes["fecha_hora_inicio"].dt.hour.astype("Int64")
    fact["id_estacion_origen"] = viajes["id_estacion_origen"]
    fact["id_estacion_destino"] = viajes["id_estacion_destino"]
    fact["id_usuario"] = viajes["id_usuario"]
    fact["duracion_min"] = (viajes["duracion_seg"].astype("float64") / 60).round(1)
    fact["es_circular"] = (viajes["id_estacion_origen"] == viajes["id_estacion_destino"]).astype("bool")
    return fact[list(ESQUEMA_FACT_VIAJES)]


# --------------------------------------------------------------------------
# Verificación y ejecución
# --------------------------------------------------------------------------


def verificar(fact, dim_fecha, dim_estacion, dim_usuario, filas_silver: int, anio_viaje: pd.Series) -> pd.DataFrame:
    """Controles de la Tarea 4. Devuelve los usuarios huérfanos por año."""
    if len(fact) != filas_silver:
        raise AssertionError(f"fact_viajes tiene {len(fact)} filas y silver/viajes {filas_silver}")
    for nombre, dim in [("dim_fecha", dim_fecha), ("dim_estacion", dim_estacion), ("dim_usuario", dim_usuario)]:
        clave = dim.columns[0]
        if dim[clave].duplicated().any() or dim[clave].isna().any():
            raise AssertionError(f"{nombre}: la clave {clave} no es única o tiene nulos")

    sin_fecha = ~fact["fecha_key"].isin(dim_fecha["fecha_key"])
    if sin_fecha.any():
        raise AssertionError(f"{sin_fecha.sum()} viajes con fecha_key fuera de dim_fecha")
    for lado in ("origen", "destino"):
        sin_estacion = ~fact[f"id_estacion_{lado}"].isin(dim_estacion["id_estacion"])
        if sin_estacion.any():
            raise AssertionError(f"{sin_estacion.sum()} viajes con id_estacion_{lado} fuera de dim_estacion")

    # Usuarios huérfanos: no es un error, se informa (ver DECISIONES.md).
    con_usuario = fact["id_usuario"].notna()
    huerfano = con_usuario & ~fact["id_usuario"].isin(dim_usuario["id_usuario"])
    return pd.DataFrame({"anio": anio_viaje, "con_usuario": con_usuario, "huerfano": huerfano}).groupby("anio").sum()


def _fmt(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def ejecutar() -> None:
    viajes = leer_parquet(config.SILVER / "viajes")
    usuarios = leer_parquet(config.SILVER / "usuarios")

    tablas = {
        "dim_fecha": (construir_dim_fecha(viajes), ESQUEMA_DIM_FECHA),
        "dim_estacion": (construir_dim_estacion(viajes), ESQUEMA_DIM_ESTACION),
        "dim_usuario": (construir_dim_usuario(usuarios), ESQUEMA_DIM_USUARIO),
        "fact_viajes": (construir_fact_viajes(viajes), ESQUEMA_FACT_VIAJES),
    }
    for nombre, (df, esquema) in tablas.items():
        validar_esquema(df, esquema, f"gold/{nombre}")

    huerfanos = verificar(
        tablas["fact_viajes"][0], tablas["dim_fecha"][0], tablas["dim_estacion"][0], tablas["dim_usuario"][0],
        filas_silver=len(viajes), anio_viaje=viajes["anio_fuente"],
    )

    for nombre, (df, _) in tablas.items():
        guardar_parquet(df, config.GOLD / nombre)
        log.info("gold/%s: %s filas", nombre, _fmt(len(df)))
    for anio, r in huerfanos.iterrows():
        pct = 100 * r.huerfano / r.con_usuario if r.con_usuario else 0
        log.info("  %d: %s viajes con id_usuario, %s sin match en dim_usuario (%.1f %%)",
                 anio, _fmt(int(r.con_usuario)), _fmt(int(r.huerfano)), pct)
