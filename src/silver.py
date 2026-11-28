"""Capa silver: datos limpios, con un esquema único para los tres años.

Todo lo que cambia entre años (nombres de columnas y formatos de fecha) está en
los diccionarios MAPEO_* y FORMATO_* de este archivo. El resto del código es
igual para todos los años.
"""

import logging
import unicodedata

import pandas as pd

from src import config
from src.comun import filas_parquet, guardar_parquet, leer_parquet, validar_esquema

log = logging.getLogger(__name__)

# --------------------------------------------------------------------------
# Esquemas canónicos
# --------------------------------------------------------------------------

ESQUEMA_VIAJES = {
    "id_viaje": "string",
    "fecha_hora_inicio": "datetime64[ns]",
    "fecha_hora_fin": "datetime64[ns]",
    "duracion_seg": "Int64",
    "id_estacion_origen": "Int64",
    "nombre_estacion_origen": "string",
    "id_estacion_destino": "Int64",
    "nombre_estacion_destino": "string",
    "id_usuario": "string",
    "anio_fuente": "Int64",
}
ESQUEMA_CUARENTENA = {**ESQUEMA_VIAJES, "motivo": "string"}

ESQUEMA_USUARIOS = {
    "id_usuario": "string",
    "genero": "string",
    "edad": "Int64",
    "fecha_alta": "datetime64[ns]",
    "anio_fuente": "Int64",
}
ESQUEMA_USUARIOS_CUARENTENA = {**ESQUEMA_USUARIOS, "motivo": "string"}

# --------------------------------------------------------------------------
# Diferencias entre años (salen de la tabla de la Tarea 1, ver DECISIONES.md)
# --------------------------------------------------------------------------

# Columna original -> columna canónica. Lo que no está en el mapeo se descarta.
# 2016 no trae id de viaje, id de usuario ni una duración en segundos: se
# completan en `completar_viajes`.
MAPEO_VIAJES = {
    2016: {
        "fecha_origen_recorrido": "fecha_hora_inicio",
        "fecha_destino_recorrido": "fecha_hora_fin",
        "id_estacion_origen": "id_estacion_origen",
        "nombre_estacion_origen": "nombre_estacion_origen",
        "id_estacion_destino": "id_estacion_destino",
        "nombre_estacion_destino": "nombre_estacion_destino",
    },
    2019: {
        "Id_recorrido": "id_viaje",
        "fecha_origen_recorrido": "fecha_hora_inicio",
        "fecha_destino_recorrido": "fecha_hora_fin",
        "duracion_recorrido": "duracion_seg",
        "id_estacion_origen": "id_estacion_origen",
        "nombre_estacion_origen": "nombre_estacion_origen",
        "id_estacion_destino": "id_estacion_destino",
        "nombre_estacion_destino": "nombre_estacion_destino",
        "id_usuario": "id_usuario",
    },
    2024: {
        "id_recorrido": "id_viaje",
        "fecha_origen_recorrido": "fecha_hora_inicio",
        "fecha_destino_recorrido": "fecha_hora_fin",
        "duracion_recorrido": "duracion_seg",
        "id_estacion_origen": "id_estacion_origen",
        "nombre_estacion_origen": "nombre_estacion_origen",
        "id_estacion_destino": "id_estacion_destino",
        "nombre_estacion_destino": "nombre_estacion_destino",
        "id_usuario": "id_usuario",
    },
}

FORMATO_FECHA_VIAJES = {
    2016: "%Y-%m-%d %H:%M:%S",
    2019: "%Y-%m-%d %H:%M:%S",
    2024: "%Y-%m-%d %H:%M:%S",
}

# En usuarios la fecha y la hora de alta vienen en columnas separadas; se
# renombran a fecha_alta / hora_alta y se combinan en `transformar_usuarios`.
MAPEO_USUARIOS = {
    2016: {"id_usuario": "id_usuario", "genero_usuario": "genero", "edad_usuario": "edad",
           "fecha_alta": "fecha_alta", "hora_alta": "hora_alta"},
    2019: {"ID_usuario": "id_usuario", "genero_usuario": "genero", "edad_usuario": "edad",
           "fecha_alta": "fecha_alta", "hora_alta": "hora_alta"},
    2024: {"id_usuario": "id_usuario", "genero_usuario": "genero", "edad_usuario": "edad",
           "fecha_alta": "fecha_alta", "hora_alta": "hora_alta"},
}

# Formato de "fecha_alta hora_alta" concatenados con un espacio.
FORMATO_FECHA_USUARIOS = {
    2016: "%d-%m-%y %I:%M:%S %p",   # 01-01-16 3:45:19 AM
    2019: "%Y-%m-%d %H:%M:%S",
    2024: "%Y-%m-%d %H:%M:%S",
}

# Valores relevados con value_counts() en la Tarea 1: 2016 usa M/F; 2019 y 2024
# MALE/FEMALE/OTHER (2019 además con nulos). Se agregan variantes en español
# por robustez. Cualquier otro valor (o nulo) -> DESCONOCIDO.
MAPEO_GENERO = {
    "F": "F", "FEMALE": "F", "FEMENINO": "F", "MUJER": "F",
    "M": "M", "MALE": "M", "MASCULINO": "M", "HOMBRE": "M",
    "OTHER": "OTRO", "OTRO": "OTRO", "X": "OTRO",
}

EDAD_MIN, EDAD_MAX = 16, 90
DURACION_MAX_SEG = 24 * 60 * 60

# --------------------------------------------------------------------------
# Transformaciones (iguales para todos los años)
# --------------------------------------------------------------------------


def renombrar(df: pd.DataFrame, mapeo: dict[str, str]) -> pd.DataFrame:
    faltan = set(mapeo) - set(df.columns)
    if faltan:
        raise KeyError(f"Columnas del mapeo que no están en bronze: {sorted(faltan)}")
    return df.rename(columns=mapeo)[list(mapeo.values())]


def limpiar_id(s: pd.Series) -> pd.Series:
    """Ids como texto limpio: sin espacios, sin el sufijo 'BAEcobici' (2019) y sin
    el '.0' de los ids que se exportaron como float (id_usuario 2024)."""
    return (
        s.astype("string")
        .str.strip()
        .str.replace(r"BAEcobici$", "", regex=True)
        .str.replace(r"\.0$", "", regex=True)
        .replace("", pd.NA)
    )


def a_entero(s: pd.Series) -> pd.Series:
    """Texto -> Int64. Lo que no es número (p. ej. 'NA' de 2019) queda nulo."""
    return pd.to_numeric(s, errors="coerce").astype("Int64")


def a_fecha(s: pd.Series, formato: str) -> pd.Series:
    """Texto -> datetime64[ns]. Lo que no respeta el formato queda NaT."""
    return pd.to_datetime(s, format=formato, errors="coerce").astype("datetime64[ns]")


def _normalizar_texto(valor: str) -> str:
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFKD", valor) if not unicodedata.combining(c)
    )
    return " ".join(sin_tildes.upper().split())


def normalizar_estacion(s: pd.Series) -> pd.Series:
    """Nombre de estación normalizado.

    - quita el prefijo de código 'NNN - ' de 2019/2024 (no coincide con el id),
    - quita tildes (2016 escribe 'Pacífico', 2019 'PACIFICO'),
    - mayúsculas, sin espacios al principio/fin y sin espacios múltiples.

    Se normalizan solo los valores distintos (~400) y se mapean, en vez de
    procesar millones de filas una por una.
    """
    s = s.astype("string").str.replace(r"^\s*\d+\s*-\s*", "", regex=True)
    unicos = s.dropna().unique()
    tabla = {v: _normalizar_texto(v) for v in unicos}
    return s.map(tabla).astype("string").replace("", pd.NA)


def normalizar_genero(s: pd.Series) -> pd.Series:
    return (
        s.astype("string").str.strip().str.upper()
        .map(MAPEO_GENERO).fillna("DESCONOCIDO").astype("string")
    )


# --------------------------------------------------------------------------
# Viajes
# --------------------------------------------------------------------------


def transformar_viajes(df: pd.DataFrame, anio: int) -> pd.DataFrame:
    """Bronze de un año -> esquema canónico de viajes (todavía sin controles)."""
    df = renombrar(df, MAPEO_VIAJES[anio])
    fmt = FORMATO_FECHA_VIAJES[anio]

    out = pd.DataFrame(index=df.index)
    if "id_viaje" in df:
        out["id_viaje"] = limpiar_id(df["id_viaje"])
    else:
        # 2016 no trae id: se genera a partir del número de fila de bronze (que
        # siempre tiene el mismo orden que el archivo original -> idempotente).
        out["id_viaje"] = (f"{anio}-" + pd.Series(range(1, len(df) + 1), index=df.index).astype(str)).astype("string")

    out["fecha_hora_inicio"] = a_fecha(df["fecha_hora_inicio"], fmt)
    out["fecha_hora_fin"] = a_fecha(df["fecha_hora_fin"], fmt)

    if "duracion_seg" in df:
        # Segundos, en 2019 con separador de miles ("2,814").
        out["duracion_seg"] = a_entero(df["duracion_seg"].str.replace(",", "", regex=False))
    else:
        # 2016 la trae como timedelta de texto y no coincide con fin - inicio
        # (ver DECISIONES.md): se calcula desde las fechas, como pide el enunciado.
        out["duracion_seg"] = (
            (out["fecha_hora_fin"] - out["fecha_hora_inicio"]).dt.total_seconds().round().astype("Int64")
        )

    for lado in ("origen", "destino"):
        out[f"id_estacion_{lado}"] = a_entero(limpiar_id(df[f"id_estacion_{lado}"]))
        out[f"nombre_estacion_{lado}"] = normalizar_estacion(df[f"nombre_estacion_{lado}"])

    out["id_usuario"] = limpiar_id(df["id_usuario"]) if "id_usuario" in df else pd.Series(pd.NA, index=df.index, dtype="string")
    out["anio_fuente"] = pd.Series(anio, index=df.index, dtype="Int64")
    return out[list(ESQUEMA_VIAJES)]


def aplicar_calidad(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Devuelve (validos, cuarentena). Cada fila rechazada guarda solo el primer
    motivo, en el orden de la tabla del enunciado."""
    motivo = pd.Series(pd.NA, index=df.index, dtype="string")

    reglas = [
        ("FECHA_INVALIDA", lambda: df["fecha_hora_inicio"].isna() | df["fecha_hora_fin"].isna()),
        ("ESTACION_NULA", lambda: df["id_estacion_origen"].isna() | df["id_estacion_destino"].isna()),
        ("FIN_ANTERIOR_A_INICIO", lambda: df["fecha_hora_fin"] < df["fecha_hora_inicio"]),
        ("DURACION_MAYOR_24H", lambda: (df["duracion_seg"] > DURACION_MAX_SEG).fillna(False)),
        # Se busca el duplicado solo entre las filas que pasaron las reglas
        # anteriores: así, si una copia es inválida, la copia válida sobrevive.
        ("DUPLICADO", lambda: motivo.isna() & df["id_viaje"].where(motivo.isna()).duplicated(keep="first")),
    ]
    for nombre, condicion in reglas:
        motivo = motivo.mask(motivo.isna() & condicion(), nombre)

    validos = df[motivo.isna()].reset_index(drop=True)
    cuarentena = df[motivo.notna()].assign(motivo=motivo[motivo.notna()]).reset_index(drop=True)
    return validos, cuarentena


def construir_viajes() -> tuple[pd.DataFrame, pd.DataFrame]:
    partes = []
    for anio in config.ANIOS:
        carpeta = config.BRONZE / "recorridos" / f"anio={anio}"
        df = leer_parquet(carpeta, columnas=list(MAPEO_VIAJES[anio]))
        partes.append(transformar_viajes(df, anio))
        log.info("silver/viajes %d: %s filas transformadas", anio, _fmt(len(df)))
        del df
    viajes = pd.concat(partes, ignore_index=True)
    del partes
    return aplicar_calidad(viajes)


# --------------------------------------------------------------------------
# Usuarios
# --------------------------------------------------------------------------


def transformar_usuarios(df: pd.DataFrame, anio: int) -> pd.DataFrame:
    df = renombrar(df, MAPEO_USUARIOS[anio])
    out = pd.DataFrame(index=df.index)
    out["id_usuario"] = limpiar_id(df["id_usuario"])
    out["genero"] = normalizar_genero(df["genero"])
    edad = a_entero(df["edad"])
    # Edades fuera de rango no se rechazan: se reemplazan por nulo (enunciado).
    out["edad"] = edad.where(edad.between(EDAD_MIN, EDAD_MAX).fillna(False)).astype("Int64")
    texto = df["fecha_alta"].str.strip() + " " + df["hora_alta"].str.strip()
    out["fecha_alta"] = a_fecha(texto, FORMATO_FECHA_USUARIOS[anio])
    out["anio_fuente"] = pd.Series(anio, index=df.index, dtype="Int64")
    return out[list(ESQUEMA_USUARIOS)]


def calidad_usuarios(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """id_usuario no nulo y sin duplicados (se queda el de fecha_alta más reciente).

    Como en viajes, los rechazados no se borran: van a una cuarentena con motivo.
    """
    motivo = pd.Series(pd.NA, index=df.index, dtype="string")
    motivo = motivo.mask(df["id_usuario"].isna(), "ID_NULO")

    # Orden: más reciente primero (NaT al final; a igual fecha, el año más nuevo).
    orden = df.sort_values(["fecha_alta", "anio_fuente"], ascending=False, na_position="last", kind="stable").index
    dup = df.loc[orden, "id_usuario"].where(motivo.loc[orden].isna()).duplicated(keep="first")
    dup = dup.reindex(df.index) & motivo.isna()
    motivo = motivo.mask(dup, "DUPLICADO")

    validos = df[motivo.isna()].reset_index(drop=True)
    cuarentena = df[motivo.notna()].assign(motivo=motivo[motivo.notna()]).reset_index(drop=True)
    return validos, cuarentena


def construir_usuarios() -> tuple[pd.DataFrame, pd.DataFrame]:
    partes = []
    for anio in config.ANIOS:
        carpeta = config.BRONZE / "usuarios" / f"anio={anio}"
        partes.append(transformar_usuarios(leer_parquet(carpeta, columnas=list(MAPEO_USUARIOS[anio])), anio))
    return calidad_usuarios(pd.concat(partes, ignore_index=True))


# --------------------------------------------------------------------------
# Verificación y ejecución
# --------------------------------------------------------------------------


def conciliar(dataset_bronze: str, validos: pd.DataFrame, cuarentena: pd.DataFrame) -> pd.DataFrame:
    """filas bronze = filas silver + filas cuarentena, por año. Devuelve la tabla."""
    filas = []
    for anio in config.ANIOS:
        b = filas_parquet(config.BRONZE / dataset_bronze / f"anio={anio}")
        s = int((validos["anio_fuente"] == anio).sum())
        c = int((cuarentena["anio_fuente"] == anio).sum())
        filas.append({"anio": anio, "filas_bronze": b, "filas_silver": s, "filas_cuarentena": c})
        if b != s + c:
            raise AssertionError(f"{dataset_bronze} {anio}: bronze {b} != silver {s} + cuarentena {c}")
    return pd.DataFrame(filas)


def _fmt(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def ejecutar() -> None:
    viajes, cuarentena = construir_viajes()
    validar_esquema(viajes, ESQUEMA_VIAJES, "silver/viajes")
    validar_esquema(cuarentena, ESQUEMA_CUARENTENA, "silver/viajes_cuarentena")
    if viajes["id_viaje"].duplicated().any():
        raise AssertionError("silver/viajes: id_viaje no es único")
    tabla = conciliar("recorridos", viajes, cuarentena)
    guardar_parquet(viajes, config.SILVER / "viajes")
    guardar_parquet(cuarentena, config.SILVER / "viajes_cuarentena")
    for _, r in tabla.iterrows():
        log.info("silver/viajes %d: bronze %s = silver %s + cuarentena %s",
                 r.anio, _fmt(r.filas_bronze), _fmt(r.filas_silver), _fmt(r.filas_cuarentena))
    for (anio, mot), n in cuarentena.groupby(["anio_fuente", "motivo"]).size().items():
        log.info("  cuarentena %d %-22s %s", anio, mot, _fmt(n))
    del viajes, cuarentena

    usuarios, usu_cuarentena = construir_usuarios()
    validar_esquema(usuarios, ESQUEMA_USUARIOS, "silver/usuarios")
    validar_esquema(usu_cuarentena, ESQUEMA_USUARIOS_CUARENTENA, "silver/usuarios_cuarentena")
    if usuarios["id_usuario"].duplicated().any():
        raise AssertionError("silver/usuarios: id_usuario no es único")
    tabla = conciliar("usuarios", usuarios, usu_cuarentena)
    guardar_parquet(usuarios, config.SILVER / "usuarios")
    guardar_parquet(usu_cuarentena, config.SILVER / "usuarios_cuarentena")
    for _, r in tabla.iterrows():
        log.info("silver/usuarios %d: bronze %s = silver %s + cuarentena %s",
                 r.anio, _fmt(r.filas_bronze), _fmt(r.filas_silver), _fmt(r.filas_cuarentena))
