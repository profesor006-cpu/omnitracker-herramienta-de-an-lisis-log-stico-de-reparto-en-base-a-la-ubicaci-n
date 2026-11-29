import math
import unicodedata
from typing import Dict, Iterable, List, Optional, Tuple
import pandas as pd

_COORDENADAS_BASE: Dict[str, Tuple[float, float]] = {
    "LIBERTADOR": (10.4806, -66.9036),
    "CHACAO": (10.4958, -66.8537),
    "BARUTA": (10.4339, -66.8756),
    "SUCRE": (10.4833, -66.8167),
    "EL HATILLO": (10.4214, -66.8247),
    "GUAICAIPURO": (10.3446, -67.0433),
    "CARRIZAL": (10.3489, -66.9853),
    "LOS SALIAS": (10.3636, -66.9681),
    "PLAZA": (10.4703, -66.6156),
    "ZAMORA": (10.4686, -66.6075),
    "VARGAS": (10.6000, -66.9333),
    "VALENCIA": (10.1620, -68.0077),
    "NAGUANAGUA": (10.2569, -68.0100),
    "SAN DIEGO": (10.2547, -67.9558),
    "PUERTO CABELLO": (10.4731, -68.0125),
    "MARACAIBO": (10.6427, -71.6125),
    "SAN FRANCISCO": (10.5944, -71.6400),
    "CABIMAS": (10.3914, -71.4414),
    "LIBERTADOR (MERIDA)": (8.5897, -71.1561),
    "IRIBARREN": (10.0647, -69.3456),
    "GIRARDOT": (10.2469, -67.5958),
    "CARONI": (8.2997, -62.7244),
    "SAO PAULO": (-23.5505, -46.6333),
    "RIO DE JANEIRO": (-22.9068, -43.1729),
    "BOA VISTA": (2.8235, -60.6758),
    "BOGOTA": (4.7110, -74.0721),
    "CIUDAD DE MEXICO": (19.4326, -99.1332),
}


def normalizar_zona(valor: Optional[str]) -> str:
    if not valor or not isinstance(valor, str):
        return ""
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", valor)
        if unicodedata.category(c) != "Mn"
    )
    return " ".join(sin_tildes.strip().upper().split())


COORDENADAS_ZONAS: Dict[str, Tuple[float, float]] = {
    normalizar_zona(k): v for k, v in _COORDENADAS_BASE.items()
}


def obtener_coordenadas(
    zona: Optional[str],
    catalogo_extra: Optional[Dict[str, Tuple[float, float]]] = None,
) -> Tuple[Optional[float], Optional[float]]:
    clave = normalizar_zona(zona)
    if not clave:
        return (None, None)

    if catalogo_extra:
        extra_norm = {normalizar_zona(k): v for k, v in catalogo_extra.items() if v is not None}
        if clave in extra_norm:
            return extra_norm[clave]

    return COORDENADAS_ZONAS.get(clave, (None, None))


def calcular_distancia_haversine(
    lat1: Optional[float],
    lon1: Optional[float],
    lat2: Optional[float],
    lon2: Optional[float],
    decimales: int = 2,
) -> float:
    if None in (lat1, lon1, lat2, lon2):
        return 0.0

    try:
        vals = [float(lat1), float(lon1), float(lat2), float(lon2)]
    except (TypeError, ValueError):
        return 0.0

    if any(math.isnan(v) or math.isinf(v) for v in vals):
        return 0.0

    lat1_f, lon1_f, lat2_f, lon2_f = vals
    radio_tierra_km = 6371.0
    phi1, phi2 = math.radians(lat1_f), math.radians(lat2_f)
    dphi = math.radians(lat2_f - lat1_f)
    dlambda = math.radians(lon2_f - lon1_f)

    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    a = min(1.0, max(0.0, a))
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return round(radio_tierra_km * c, decimales)


def calcular_ratio_tiempo_distancia(
    df: pd.DataFrame,
    col_zona: str = "municipio",
    col_tiempo: str = "tiempo_real_h",
    col_distancia: str = "distancia_km",
    col_salida: str = "ratio_tiempo_dist_h_km",
    ascendente: bool = False,
) -> pd.DataFrame:
    columnas_req = {col_zona, col_tiempo, col_distancia}
    if df.empty or not columnas_req.issubset(df.columns):
        return pd.DataFrame(columns=[col_zona, col_salida])

    df_val = df.copy()
    df_val["_zona_limpia"] = df_val[col_zona].apply(
        lambda x: " ".join(str(x).strip().split()) if pd.notna(x) and str(x).strip() else None
    )
    df_val[col_tiempo] = pd.to_numeric(df_val[col_tiempo], errors="coerce")
    df_val[col_distancia] = pd.to_numeric(df_val[col_distancia], errors="coerce")

    df_val = df_val[
        df_val["_zona_limpia"].notna()
        & df_val[col_tiempo].notna()
        & df_val[col_distancia].notna()
        & (df_val[col_distancia] > 0)
    ].copy()

    if df_val.empty:
        return pd.DataFrame(columns=[col_zona, col_salida])

    df_val[col_salida] = df_val[col_tiempo] / df_val[col_distancia]

    resumen = (
        df_val.groupby("_zona_limpia", as_index=False)[col_salida]
        .mean()
        .rename(columns={"_zona_limpia": col_zona})
        .round(4)
        .sort_values(by=col_salida, ascending=ascendente)
        .reset_index(drop=True)
    )
    return resumen


def listar_zonas_sin_envios(
    df_envios: pd.DataFrame,
    zonas_catalogo: Optional[Iterable[str]] = None,
    col_zona: str = "municipio_destino",
    col_total: Optional[str] = None,
) -> List[str]:
    if col_total and col_total in df_envios.columns and col_zona in df_envios.columns:
        totales = pd.to_numeric(df_envios[col_total], errors="coerce").fillna(0)
        sin_envios = (
            df_envios.loc[totales <= 0, col_zona]
            .dropna()
            .astype(str)
            .map(lambda s: " ".join(s.strip().split()))
        )
        return list(dict.fromkeys(z for z in sin_envios if z))

    catalogo = list(zonas_catalogo) if zonas_catalogo is not None else list(COORDENADAS_ZONAS.keys())
    catalogo_limpio = [
        " ".join(str(z).strip().split())
        for z in catalogo
        if z is not None and str(z).strip()
    ]

    if df_envios.empty or col_zona not in df_envios.columns:
        return list(dict.fromkeys(catalogo_limpio))

    zonas_activas_norm = {
        normalizar_zona(z)
        for z in df_envios[col_zona].dropna().astype(str)
        if normalizar_zona(z)
    }

    resultado: List[str] = []
    vistos: set[str] = set()
    for zona in catalogo_limpio:
        z_norm = normalizar_zona(zona)
        if z_norm and z_norm not in zonas_activas_norm and z_norm not in vistos:
            vistos.add(z_norm)
            resultado.append(zona)
    return resultado


def enriquecer_coordenadas_df(
    df: pd.DataFrame,
    col_zona: str = "municipio",
    col_lat: str = "lat",
    col_lon: str = "lon",
) -> pd.DataFrame:
    if df.empty or col_zona not in df.columns:
        return df.copy()

    out = df.copy()
    coords = out[col_zona].apply(obtener_coordenadas)
    lats = coords.apply(lambda t: t[0])
    lons = coords.apply(lambda t: t[1])

    if col_lat in out.columns:
        out[col_lat] = pd.to_numeric(out[col_lat], errors="coerce").fillna(lats)
    else:
        out[col_lat] = lats

    if col_lon in out.columns:
        out[col_lon] = pd.to_numeric(out[col_lon], errors="coerce").fillna(lons)
    else:
        out[col_lon] = lons

    return out
