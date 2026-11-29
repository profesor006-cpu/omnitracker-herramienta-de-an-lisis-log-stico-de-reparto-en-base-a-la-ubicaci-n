import math
from typing import Dict, Iterable, List, Optional, Tuple
import pandas as pd

# Catálogo base de coordenadas (lat, lon) para zonas del proyecto
COORDENADAS_ZONAS: Dict[str, Tuple[float, float]] = {
    # Venezuela (zonas usadas en data_provider.py y operations_provider.py)
    "Libertador": (10.4806, -66.9036),          # Distrito Capital (Caracas)
    "Chacao": (10.4958, -66.8537),              # Miranda
    "Baruta": (10.4339, -66.8756),              # Miranda
    "Sucre": (10.4833, -66.8167),               # Miranda
    "El Hatillo": (10.4214, -66.8247),          # Miranda
    "Valencia": (10.1620, -68.0077),            # Carabobo
    "Naguanagua": (10.2569, -68.0100),          # Carabobo
    "Maracaibo": (10.6427, -71.6125),           # Zulia
    "San Francisco": (10.5944, -71.6400),       # Zulia
    "Libertador (Mérida)": (8.5897, -71.1561),  # Mérida
    # Referencias regionales usadas en data_provider.py
    "São Paulo": (-23.5505, -46.6333),
    "Rio de Janeiro": (-22.9068, -43.1729),
    "Boa Vista": (2.8235, -60.6758),
    "Bogotá": (4.7110, -74.0721),
    "Ciudad de México": (19.4326, -99.1332),
}


def obtener_coordenadas(zona: str) -> Tuple[Optional[float], Optional[float]]:
    """Retorna (lat, lon) de una zona si está registrada, o (None, None) si no existe."""
    if not zona:
        return (None, None)
    return COORDENADAS_ZONAS.get(zona.strip(), (None, None))


def calcular_distancia_haversine(
    lat1: Optional[float],
    lon1: Optional[float],
    lat2: Optional[float],
    lon2: Optional[float],
    decimales: int = 2,
) -> float:
    """
    Calcula la distancia en kilómetros (km) entre dos puntos geográficos
    usando la fórmula de Haversine (R = 6371.0 km).
    """
    if None in (lat1, lon1, lat2, lon2):
        return 0.0

    radio_tierra_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return round(radio_tierra_km * c, decimales)


def calcular_ratio_tiempo_distancia(
    df: pd.DataFrame,
    col_zona: str = "municipio",
    col_tiempo: str = "tiempo_real_h",
    col_distancia: str = "distancia_km",
    col_salida: str = "ratio_tiempo_dist_h_km",
) -> pd.DataFrame:
    """
    Pregunta 3: Calcula el ratio promedio tiempo / distancia por zona.
    Excluye filas con distancia <= 0 o tiempos nulos para evitar divisiones inválidas.
    """
    if df.empty:
        return pd.DataFrame(columns=[col_zona, col_salida])

    df_val = df.copy()
    df_val[col_tiempo] = pd.to_numeric(df_val[col_tiempo], errors="coerce")
    df_val[col_distancia] = pd.to_numeric(df_val[col_distancia], errors="coerce")

    df_val = df_val[
        df_val[col_zona].notna()
        & df_val[col_tiempo].notna()
        & df_val[col_distancia].notna()
        & (df_val[col_distancia] > 0)
    ].copy()

    if df_val.empty:
        return pd.DataFrame(columns=[col_zona, col_salida])

    df_val[col_salida] = df_val[col_tiempo] / df_val[col_distancia]

    resumen = (
        df_val.groupby(col_zona, as_index=False)[col_salida]
        .mean()
        .round(4)
        .sort_values(by=col_salida, ascending=False)
        .reset_index(drop=True)
    )
    return resumen


def listar_zonas_sin_envios(
    df_envios: pd.DataFrame,
    zonas_catalogo: Optional[Iterable[str]] = None,
    col_zona: str = "municipio_destino",
    col_total: Optional[str] = None,
) -> List[str]:
    """
    Pregunta 2: Identifica zonas sin envíos.
    - Si se pasa `col_total` (por ejemplo, 'total_envios' en un df agregado), marca las zonas con 0.
    - Si no, compara `zonas_catalogo` (o las claves de COORDENADAS_ZONAS) contra las zonas presentes en `df_envios`.
    """
    if col_total and col_total in df_envios.columns and col_zona in df_envios.columns:
        sin_envios = (
            df_envios[pd.to_numeric(df_envios[col_total], errors="coerce").fillna(0) == 0][col_zona]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )
        return sin_envios

    catalogo = list(zonas_catalogo) if zonas_catalogo is not None else list(COORDENADAS_ZONAS.keys())
    if df_envios.empty or col_zona not in df_envios.columns:
        return catalogo

    zonas_activas = set(df_envios[col_zona].dropna().astype(str).str.strip())
    return [z for z in catalogo if z.strip() not in zonas_activas]
