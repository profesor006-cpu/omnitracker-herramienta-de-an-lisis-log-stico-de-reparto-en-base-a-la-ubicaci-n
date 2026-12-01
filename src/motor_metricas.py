import pandas as pd
import numpy as np
from src.geo_utils import COORDENADAS_ESTADOS_VE, _normalizar_clave

COLS_ZONAS = [
    "fuente",
    "pais",
    "estado",
    "municipio",
    "lat",
    "lon",
    "total_envios",
    "distancia_prom_km",
    "ratio_tiempo_dist_h_km",
    "pct_retraso",
]

COLS_HORARIOS = ["fuente", "dia_semana", "dia_nombre", "hora", "total_envios"]

COLS_TIEMPOS = [
    "fuente",
    "zona",
    "total_envios",
    "preparacion_prom_h",
    "transporte_prom_h",
    "eta_estimado_prom_h",
    "duracion_real_prom_h",
    "desviacion_prom_h",
    "pct_retraso",
]

DIAS_SEMANA = {
    0: "Lunes",
    1: "Martes",
    2: "Miércoles",
    3: "Jueves",
    4: "Viernes",
    5: "Sábado",
    6: "Domingo",
}

# Catálogo base de estados venezolanos para detectar zonas con 0 envíos en SkyTrack (Pregunta 2)
CATALOGO_BASE_SKYTRACK = [
    ("Distrito Capital", "Libertador"),
    ("Miranda", "Chacao"),
    ("Carabobo", "Valencia"),
    ("Zulia", "Maracaibo"),
    ("Lara", "Iribarren"),
    ("Aragua", "Girardot"),
    ("Anzoategui", "Simon Bolivar"),
    ("Bolivar", "Caroni"),
    ("Merida", "Libertador (Mérida)"),
    ("Tachira", "San Cristobal"),
    ("Nueva Esparta", "Marino"),
    ("La Guaira", "Vargas"),
]


def calcular_metricas_zonas(df_maestro: pd.DataFrame) -> pd.DataFrame:
    """Preguntas 1, 2, 3 y 5: volumen, zonas en 0, ratio tiempo/distancia y % retrasos."""
    if df_maestro is None or df_maestro.empty:
        return pd.DataFrame(columns=COLS_ZONAS)

    df = df_maestro.copy()
    df["ratio_fila"] = np.where(
        df["distancia_km"] > 0,
        df["duracion_real_h"] / df["distancia_km"],
        np.nan,
    )

    agrupado = (
        df.groupby(["fuente", "pais", "estado", "municipio"], as_index=False)
        .agg(
            lat=("lat", "mean"),
            lon=("lon", "mean"),
            total_envios=("duracion_real_h", "count"),
            distancia_prom_km=("distancia_km", "mean"),
            ratio_tiempo_dist_h_km=("ratio_fila", "mean"),
            pct_retraso=("en_retraso", lambda s: float(s.mean()) * 100.0),
        )
    )

    agrupado["distancia_prom_km"] = agrupado["distancia_prom_km"].fillna(0.0).round(2)
    agrupado["ratio_tiempo_dist_h_km"] = agrupado["ratio_tiempo_dist_h_km"].fillna(0.0).round(4)
    agrupado["pct_retraso"] = agrupado["pct_retraso"].fillna(0.0).round(2)

    # Pregunta 2: añadir zonas de referencia de Venezuela con 0 envíos para SkyTrack
    if "SkyTrack" in agrupado["fuente"].values:
        activos_st = set(
            _normalizar_clave(e)
            for e in agrupado.loc[agrupado["fuente"] == "SkyTrack", "estado"]
        )
        filas_cero = []
        for edo, muni in CATALOGO_BASE_SKYTRACK:
            clave_e = _normalizar_clave(edo)
            if clave_e not in activos_st and clave_e in COORDENADAS_ESTADOS_VE:
                lat_e, lon_e = COORDENADAS_ESTADOS_VE[clave_e]
                filas_cero.append({
                    "fuente": "SkyTrack",
                    "pais": "Venezuela",
                    "estado": edo,
                    "municipio": muni,
                    "lat": lat_e,
                    "lon": lon_e,
                    "total_envios": 0,
                    "distancia_prom_km": 0.0,
                    "ratio_tiempo_dist_h_km": 0.0,
                    "pct_retraso": 0.0,
                })
        if filas_cero:
            agrupado = pd.concat([agrupado, pd.DataFrame(filas_cero)], ignore_index=True)

    return agrupado[COLS_ZONAS].sort_values("total_envios", ascending=False).reset_index(drop=True)


def calcular_patrones_horarios(df_maestro: pd.DataFrame) -> pd.DataFrame:
    """Pregunta 4: concentración de envíos por día de la semana y hora."""
    if df_maestro is None or df_maestro.empty:
        return pd.DataFrame(columns=COLS_HORARIOS)

    df = df_maestro.dropna(subset=["fecha_compra"]).copy()
    if df.empty:
        return pd.DataFrame(columns=COLS_HORARIOS)

    df["dia_semana"] = df["fecha_compra"].dt.dayofweek
    df["dia_nombre"] = df["dia_semana"].map(DIAS_SEMANA)
    df["hora"] = df["fecha_compra"].dt.hour

    agrupado = (
        df.groupby(["fuente", "dia_semana", "dia_nombre", "hora"], as_index=False)
        .size()
        .rename(columns={"size": "total_envios"})
    )
    return agrupado[COLS_HORARIOS].sort_values(["fuente", "dia_semana", "hora"]).reset_index(drop=True)


def calcular_tiempos_logisticos(df_maestro: pd.DataFrame) -> pd.DataFrame:
    """Preguntas 5, 6 y 7: preparación vs. transporte, ETA prometido vs. real y desviación."""
    if df_maestro is None or df_maestro.empty:
        return pd.DataFrame(columns=COLS_TIEMPOS)

    agrupado = (
        df_maestro.groupby(["fuente", "estado"], as_index=False)
        .agg(
            total_envios=("duracion_real_h", "count"),
            preparacion_prom_h=("preparacion_h", "mean"),
            transporte_prom_h=("transporte_h", "mean"),
            eta_estimado_prom_h=("eta_estimado_h", "mean"),
            duracion_real_prom_h=("duracion_real_h", "mean"),
            desviacion_prom_h=("desviacion_h", "mean"),
            pct_retraso=("en_retraso", lambda s: float(s.mean()) * 100.0),
        )
        .rename(columns={"estado": "zona"})
    )

    for col in [
        "preparacion_prom_h",
        "transporte_prom_h",
        "eta_estimado_prom_h",
        "duracion_real_prom_h",
        "desviacion_prom_h",
        "pct_retraso",
    ]:
        agrupado[col] = agrupado[col].fillna(0.0).round(2)

    return agrupado[COLS_TIEMPOS].sort_values("total_envios", ascending=False).reset_index(drop=True)