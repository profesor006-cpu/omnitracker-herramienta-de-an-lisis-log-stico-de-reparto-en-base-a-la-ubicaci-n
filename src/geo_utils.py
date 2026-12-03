import json
import math
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple
import pandas as pd

# Catálogo base de coordenadas (lat, lon) por municipio/ciudad
COORDENADAS_ZONAS: Dict[str, Tuple[float, float]] = {
    "Libertador": (10.4806, -66.9036),
    "Chacao": (10.4958, -66.8537),
    "Baruta": (10.4339, -66.8756),
    "Sucre": (10.4833, -66.8167),
    "El Hatillo": (10.4214, -66.8247),
    "La Guaira": (10.5990, -66.9332),
    "Maiquetia": (10.5944, -66.9562),
    "Valencia": (10.1620, -68.0077),
    "Naguanagua": (10.2569, -68.0100),
    "Maracaibo": (10.6427, -71.6125),
    "San Francisco": (10.5944, -71.6400),
    "Libertador (Mérida)": (8.5897, -71.1561),
    "São Paulo": (-23.5505, -46.6333),
    "Rio de Janeiro": (-22.9068, -43.1729),
    "Boa Vista": (2.8235, -60.6758),
    "Bogotá": (4.7110, -74.0721),
    "Ciudad de México": (19.4326, -99.1332),
}

# Coordenadas de respaldo por estado (Venezuela) para no perder ningún envío de los 335 municipios
COORDENADAS_ESTADOS_VE: Dict[str, Tuple[float, float]] = {
    "AMAZONAS": (5.6639, -67.6236),
    "ANZOATEGUI": (10.1362, -64.6862),
    "APURE": (7.8878, -67.4724),
    "ARAGUA": (10.2469, -67.5958),
    "BARINAS": (8.6226, -70.2075),
    "BOLIVAR": (8.1292, -63.5409),
    "CARABOBO": (10.1620, -68.0077),
    "COJEDES": (9.6612, -68.5827),
    "DELTA AMACURO": (9.0581, -62.0500),
    "DISTRITO CAPITAL": (10.4806, -66.9036),
    "FALCON": (11.4045, -69.6734),
    "GUARICO": (9.9115, -67.3538),
    "LA GUAIRA": (10.5990, -66.9332),
    "VARGAS": (10.5990, -66.9332),
    "LARA": (10.0647, -69.3570),
    "MERIDA": (8.5897, -71.1561),
    "MIRANDA": (10.3445, -67.0433),
    "MONAGAS": (9.7457, -63.1832),
    "NUEVA ESPARTA": (11.0333, -63.8628),
    "PORTUGUESA": (9.0418, -69.7421),
    "SUCRE": (10.4539, -64.1826),
    "TACHIRA": (7.7669, -72.2250),
    "TRUJILLO": (9.3667, -70.4333),
    "YARACUY": (10.3399, -68.7425),
    "ZULIA": (10.6427, -71.6125),
}


def _normalizar_clave(texto: str) -> str:
    if not texto:
        return ""
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", str(texto))
        if unicodedata.category(c) != "Mn"
    )
    return " ".join(sin_tildes.upper().split())


_INDICE_ZONAS = {_normalizar_clave(k): v for k, v in COORDENADAS_ZONAS.items()}


# ---------------------------------------------------------------------------
# COORDENADAS DEL CATÁLOGO DE PAÍSES (mismo origen que database/scripts/cargaPaises.py)
# ---------------------------------------------------------------------------
# cargaPaises.py crea los estados y municipios del resto de países a partir de este dataset,
# que también trae la latitud y longitud de cada uno. Aquí se reutiliza esa misma fuente.
URL_DATASET_GEO = (
    "https://raw.githubusercontent.com/dr5hn/"
    "countries-states-cities-database/master/json/countries%2Bstates%2Bcities.json"
)

# Mismos países que carga cargaPaises.py (Venezuela usa las coordenadas propias de este archivo)
PAISES_CATALOGO = {
    "AG": "ANTIGUA Y BARBUDA", "AR": "ARGENTINA", "BS": "BAHAMAS", "BB": "BARBADOS",
    "BZ": "BELICE", "BO": "BOLIVIA", "BR": "BRASIL", "CA": "CANADA", "CL": "CHILE",
    "CO": "COLOMBIA", "CR": "COSTA RICA", "CU": "CUBA", "DM": "DOMINICA", "EC": "ECUADOR",
    "SV": "EL SALVADOR", "US": "ESTADOS UNIDOS", "GD": "GRANADA", "GT": "GUATEMALA",
    "GY": "GUYANA", "HT": "HAITI", "HN": "HONDURAS", "JM": "JAMAICA", "MX": "MEXICO",
    "NI": "NICARAGUA", "PA": "PANAMA", "PY": "PARAGUAY", "PE": "PERU",
    "DO": "REPUBLICA DOMINICANA", "KN": "SAN CRISTOBAL Y NIEVES",
    "VC": "SAN VICENTE Y LAS GRANADINAS", "LC": "SANTA LUCIA", "SR": "SURINAM",
    "TT": "TRINIDAD Y TOBAGO", "UY": "URUGUAY", "KR": "COREA DEL SUR",
}

# Archivo local donde se guardan las coordenadas la primera vez (luego ya no se descarga nada)
RUTA_COORDENADAS = Path(__file__).resolve().parent.parent / "data" / "coordenadas_catalogo.json"


def _clave_catalogo(texto: str) -> str:
    """Normaliza igual que cargaPaises.py, para que los nombres coincidan con los de Supabase."""
    return _normalizar_clave(texto)[:100]


def _coord(lat, lon) -> Optional[List[float]]:
    try:
        return [round(float(lat), 6), round(float(lon), 6)]
    except (TypeError, ValueError):
        return None


def generar_coordenadas_catalogo(ruta: Path = RUTA_COORDENADAS) -> dict:
    """Descarga el dataset de cargaPaises.py y guarda solo las coordenadas de los países del catálogo."""
    import requests

    resp = requests.get(URL_DATASET_GEO, timeout=180)
    resp.raise_for_status()

    indice = {}
    for pais in resp.json():
        nombre_pais = PAISES_CATALOGO.get(pais.get("iso2"))
        if not nombre_pais:
            continue

        nodo_pais = {"_": _coord(pais.get("latitude"), pais.get("longitude")), "estados": {}}
        for estado in pais.get("states", []):
            nombre_estado = _clave_catalogo(estado.get("name", ""))
            if not nombre_estado:
                continue

            nodo_estado = {"_": _coord(estado.get("latitude"), estado.get("longitude")), "municipios": {}}
            for ciudad in estado.get("cities", []):
                nombre_muni = _clave_catalogo(ciudad.get("name", ""))
                coord_muni = _coord(ciudad.get("latitude"), ciudad.get("longitude"))
                if nombre_muni and coord_muni:
                    nodo_estado["municipios"][nombre_muni] = coord_muni

            nodo_pais["estados"][nombre_estado] = nodo_estado
        indice[nombre_pais] = nodo_pais

    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(indice, ensure_ascii=False), encoding="utf-8")
    return indice

_CACHE_CATALOGO: Optional[dict] = None


def _indice_coordenadas() -> dict:
    """Carga las coordenadas desde data/; solo guarda en memoria si cargó correctamente."""
    global _CACHE_CATALOGO
    if _CACHE_CATALOGO is not None:
        return _CACHE_CATALOGO
    try:
        if RUTA_COORDENADAS.exists():
            datos = json.loads(RUTA_COORDENADAS.read_text(encoding="utf-8"))
        else:
            datos = generar_coordenadas_catalogo()
        if datos:
            _CACHE_CATALOGO = datos
            return datos
    except Exception:
        pass
    return {}


def obtener_coordenadas(zona: str, estado: str = "", pais: str = "") -> Tuple[Optional[float], Optional[float]]:
    """Busca (lat, lon) de un municipio.

    - Países del catálogo distintos de Venezuela: municipio -> estado -> país.
    - Venezuela (o respaldo): catálogo manual de ciudades y coordenadas por estado.
    """
    clave_z = _normalizar_clave(zona)
    clave_e = _normalizar_clave(estado)
    clave_p = _normalizar_clave(pais)

    if clave_p and clave_p != "VENEZUELA":
        nodo_pais = _indice_coordenadas().get(clave_p)
        if nodo_pais:
            nodo_estado = nodo_pais["estados"].get(clave_e[:100])
            if nodo_estado:
                coord = nodo_estado["municipios"].get(clave_z[:100]) or nodo_estado["_"]
                if coord:
                    return (coord[0], coord[1])
            if nodo_pais["_"]:
                return (nodo_pais["_"][0], nodo_pais["_"][1])
        if clave_z in _INDICE_ZONAS:
            return _INDICE_ZONAS[clave_z]
        return (None, None)

    if clave_z in _INDICE_ZONAS:
        return _INDICE_ZONAS[clave_z]

    if clave_e in COORDENADAS_ESTADOS_VE:
        return COORDENADAS_ESTADOS_VE[clave_e]

    return (None, None)


def calcular_distancia_haversine(
    lat1: Optional[float],
    lon1: Optional[float],
    lat2: Optional[float],
    lon2: Optional[float],
    decimales: int = 2,
) -> float:
    """Calcula distancia en km entre dos puntos usando Haversine (R = 6371.0 km)."""
    if any(v is None or pd.isna(v) for v in (lat1, lon1, lat2, lon2)):
        return 0.0

    radio_tierra_km = 6371.0
    phi1, phi2 = math.radians(float(lat1)), math.radians(float(lat2))
    dphi = math.radians(float(lat2) - float(lat1))
    dlambda = math.radians(float(lon2) - float(lon1))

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
    return (
        df_val.groupby(col_zona, as_index=False)[col_salida]
        .mean()
        .round(4)
        .sort_values(by=col_salida, ascending=False)
        .reset_index(drop=True)
    )


def listar_zonas_sin_envios(
    df_envios: pd.DataFrame,
    zonas_catalogo: Optional[Iterable[str]] = None,
    col_zona: str = "municipio_destino",
    col_total: Optional[str] = None,
) -> List[str]:
    if col_total and col_total in df_envios.columns and col_zona in df_envios.columns:
        return (
            df_envios[pd.to_numeric(df_envios[col_total], errors="coerce").fillna(0) == 0][col_zona]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

    catalogo = list(zonas_catalogo) if zonas_catalogo is not None else list(COORDENADAS_ZONAS.keys())
    if df_envios.empty or col_zona not in df_envios.columns:
        return catalogo

    zonas_activas = set(df_envios[col_zona].dropna().astype(str).str.strip())
    return [z for z in catalogo if z.strip() not in zonas_activas]


if __name__ == "__main__":
    # Genera (o regenera) data/coordenadas_catalogo.json:  python -m src.geo_utils
    indice = generar_coordenadas_catalogo()
    total = sum(len(e["municipios"]) for p in indice.values() for e in p["estados"].values())
    print(f"Coordenadas guardadas: {len(indice)} países, {total} municipios -> {RUTA_COORDENADAS}")
