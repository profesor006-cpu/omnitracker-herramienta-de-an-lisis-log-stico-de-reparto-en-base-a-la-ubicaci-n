from pathlib import Path
import unicodedata
import numpy as np
import pandas as pd
from src.geo_utils import calcular_distancia_haversine, obtener_coordenadas

COLUMNAS_MAESTRAS = [
    "fuente",
    "pais",
    "estado",
    "municipio",
    "lat",
    "lon",
    "distancia_km",
    "fecha_compra",
    "preparacion_h",
    "transporte_h",
    "eta_estimado_h",
    "duracion_real_h",
    "desviacion_h",
    "en_retraso",
]


def _limpiar_texto(texto: str) -> str:
    if pd.isna(texto) or not str(texto).strip():
        return ""
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", str(texto))
        if unicodedata.category(c) != "Mn"
    )
    return " ".join(sin_tildes.lower().split())


def _normalizar_ciudad(municipio: str, estado: str = "") -> str:
    clave_muni = _limpiar_texto(municipio)
    clave_edo = _limpiar_texto(estado)

    if not clave_muni:
        return ""

    if clave_muni == "libertador" and clave_edo == "merida":
        return "Libertador (Mérida)"

    equivalencias = {
        "sao paulo": "São Paulo",
        "rio de janeiro": "Rio de Janeiro",
        "boa vista": "Boa Vista",
        "bogota": "Bogotá",
        "mexico city": "Ciudad de México",
        "distrito federal": "Ciudad de México",
        "vargas": "La Guaira",
    }
    if clave_muni in equivalencias:
        return equivalencias[clave_muni]

    return " ".join(str(municipio).strip().title().split())


def _finalizar_esquema(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=COLUMNAS_MAESTRAS)

    df = df.copy()
    df["fecha_compra"] = pd.to_datetime(df["fecha_compra"], errors="coerce", utc=False)
    # Elimina zona horaria si viene con offset (Supabase ISO) para unificar con Olist/DataCo
    if hasattr(df["fecha_compra"].dt, "tz") and df["fecha_compra"].dt.tz is not None:
        df["fecha_compra"] = df["fecha_compra"].dt.tz_localize(None)

    cols_numericas = [
        "lat",
        "lon",
        "distancia_km",
        "preparacion_h",
        "transporte_h",
        "eta_estimado_h",
        "duracion_real_h",
    ]
    for col in cols_numericas:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Rellenar lat/lon faltantes usando municipio + estado + país
    sin_coords = df["lat"].isna() | df["lon"].isna()
    if sin_coords.any():
        coords = [
            obtener_coordenadas(m, e, p)
            for m, e, p in zip(
                df.loc[sin_coords, "municipio"],
                df.loc[sin_coords, "estado"],
                df.loc[sin_coords, "pais"],
            )
        ]
        df.loc[sin_coords, "lat"] = np.array(
            [np.nan if c[0] is None else float(c[0]) for c in coords],
            dtype="float64",
        )
        df.loc[sin_coords, "lon"] = np.array(
            [np.nan if c[1] is None else float(c[1]) for c in coords],
            dtype="float64",
        )

    df = df.dropna(
        subset=[
            "fecha_compra",
            "preparacion_h",
            "transporte_h",
            "eta_estimado_h",
            "duracion_real_h",
            "lat",
            "lon",
        ]
    )
    df = df[
        (df["preparacion_h"] >= 0)
        & (df["transporte_h"] > 0)
        & (df["duracion_real_h"] > 0)
        & (df["distancia_km"] >= 0)
    ].copy()

    df["desviacion_h"] = (df["duracion_real_h"] - df["eta_estimado_h"]).round(2)
    df["en_retraso"] = df["desviacion_h"] > 0

    for col in ["distancia_km", "preparacion_h", "transporte_h", "eta_estimado_h", "duracion_real_h"]:
        df[col] = df[col].round(2)

    return df[COLUMNAS_MAESTRAS].reset_index(drop=True)


def procesar_olist(ruta_data: str = "data") -> pd.DataFrame:
    base = Path(ruta_data)
    archivos = {
        "orders": base / "olist_orders_dataset.csv",
        "customers": base / "olist_customers_dataset.csv",
        "items": base / "olist_order_items_dataset.csv",
        "sellers": base / "olist_sellers_dataset.csv",
        "geo": base / "olist_geolocation_dataset.csv",
    }
    if not archivos["orders"].exists() or not archivos["customers"].exists():
        return pd.DataFrame(columns=COLUMNAS_MAESTRAS)

    orders = pd.read_csv(archivos["orders"])
    orders = orders[orders["order_status"] == "delivered"].copy()

    customers = pd.read_csv(archivos["customers"])[
        ["customer_id", "customer_zip_code_prefix", "customer_city", "customer_state"]
    ]
    df = orders.merge(customers, on="customer_id", how="inner")

    if archivos["geo"].exists():
        geo = (
            pd.read_csv(archivos["geo"])
            .groupby("geolocation_zip_code_prefix", as_index=False)[["geolocation_lat", "geolocation_lng"]]
            .mean()
        )
        df = df.merge(
            geo.rename(
                columns={
                    "geolocation_zip_code_prefix": "customer_zip_code_prefix",
                    "geolocation_lat": "lat_dest",
                    "geolocation_lng": "lon_dest",
                }
            ),
            on="customer_zip_code_prefix",
            how="left",
        )

        if archivos["items"].exists() and archivos["sellers"].exists():
            items = pd.read_csv(archivos["items"])[["order_id", "seller_id"]].drop_duplicates("order_id")
            sellers = pd.read_csv(archivos["sellers"])[["seller_id", "seller_zip_code_prefix"]]
            df = df.merge(items, on="order_id", how="left").merge(sellers, on="seller_id", how="left")
            df = df.merge(
                geo.rename(
                    columns={
                        "geolocation_zip_code_prefix": "seller_zip_code_prefix",
                        "geolocation_lat": "lat_orig",
                        "geolocation_lng": "lon_orig",
                    }
                ),
                on="seller_zip_code_prefix",
                how="left",
            )
            df["distancia_km"] = [
                calcular_distancia_haversine(la1, lo1, la2, lo2)
                for la1, lo1, la2, lo2 in zip(df["lat_orig"], df["lon_orig"], df["lat_dest"], df["lon_dest"])
            ]
        else:
            df["distancia_km"] = 0.0
    else:
        df["lat_dest"] = np.nan
        df["lon_dest"] = np.nan
        df["distancia_km"] = 0.0

    f_compra = pd.to_datetime(df["order_purchase_timestamp"], errors="coerce")
    f_despacho = pd.to_datetime(df["order_delivered_carrier_date"], errors="coerce")
    f_entrega = pd.to_datetime(df["order_delivered_customer_date"], errors="coerce")
    f_prometida = pd.to_datetime(df["order_estimated_delivery_date"], errors="coerce")

    municipios_norm = [
        _normalizar_ciudad(c, e) for c, e in zip(df["customer_city"], df["customer_state"])
    ]

    salida = pd.DataFrame({
        "fuente": "Olist",
        "pais": "Brasil",
        "estado": df["customer_state"].astype(str).str.upper().str.strip(),
        "municipio": municipios_norm,
        "lat": df["lat_dest"],
        "lon": df["lon_dest"],
        "distancia_km": df["distancia_km"],
        "fecha_compra": f_compra,
        "preparacion_h": (f_despacho - f_compra).dt.total_seconds() / 3600.0,
        "transporte_h": (f_entrega - f_despacho).dt.total_seconds() / 3600.0,
        "eta_estimado_h": (f_prometida - f_compra).dt.total_seconds() / 3600.0,
        "duracion_real_h": (f_entrega - f_compra).dt.total_seconds() / 3600.0,
    })
    return _finalizar_esquema(salida)


def procesar_dataco(ruta_csv: str = "data/DataCoSupplyChainDataset.csv") -> pd.DataFrame:
    ruta = Path(ruta_csv)
    if not ruta.exists():
        return pd.DataFrame(columns=COLUMNAS_MAESTRAS)

    df = pd.read_csv(ruta, encoding="latin-1")

    f_compra = pd.to_datetime(df["order date (DateOrders)"], errors="coerce")
    f_despacho = pd.to_datetime(df["shipping date (DateOrders)"], errors="coerce")

    prep_h = (f_despacho - f_compra).dt.total_seconds() / 3600.0
    duracion_real_h = pd.to_numeric(df["Days for shipping (real)"], errors="coerce") * 24.0
    eta_h = pd.to_numeric(df["Days for shipment (scheduled)"], errors="coerce") * 24.0
    transporte_h = (duracion_real_h - prep_h).clip(lower=0.5)

    municipios_norm = [
        _normalizar_ciudad(c, e) for c, e in zip(df["Customer City"], df["Customer State"])
    ]
    paises_norm = (
        df["Customer Country"]
        .astype(str)
        .str.strip()
        .replace({"EE. UU.": "Estados Unidos"})
    )

    salida = pd.DataFrame({
        "fuente": "DataCo",
        "pais": paises_norm,
        "estado": df["Customer State"].astype(str).str.upper().str.strip(),
        "municipio": municipios_norm,
        "lat": df["Latitude"],
        "lon": df["Longitude"],
        "distancia_km": 0.0,
        "fecha_compra": f_compra,
        "preparacion_h": prep_h,
        "transporte_h": transporte_h,
        "eta_estimado_h": eta_h,
        "duracion_real_h": duracion_real_h,
    })
    return _finalizar_esquema(salida)


def procesar_skytrack() -> pd.DataFrame:
    """Extrae envíos entregados desde Supabase (vista analítica o tabla envios)."""
    df_sb = pd.DataFrame()
    try:
        from database.databaseOT import obtener_envios_df, listar_envios

        try:
            df_sb = obtener_envios_df()
        except Exception:
            df_sb = pd.DataFrame(listar_envios() or [])

        if df_sb.empty:
            return pd.DataFrame(columns=COLUMNAS_MAESTRAS)

        df_ent = df_sb[df_sb["estado_envio"].astype(str).str.upper() == "ENTREGADO"].copy()
        if df_ent.empty:
            return pd.DataFrame(columns=COLUMNAS_MAESTRAS)

        dur_h = (pd.to_numeric(df_ent["duracion_real_min"], errors="coerce") / 60.0).clip(lower=0.01)
        eta_h = (pd.to_numeric(df_ent["eta_estimado_min"], errors="coerce") / 60.0).clip(lower=0.01)
        municipios_norm = [
            _normalizar_ciudad(m, e)
            for m, e in zip(df_ent["municipio_destino"], df_ent["estado_destino"])
        ]

        salida = pd.DataFrame({
            "fuente": "SkyTrack",
            "pais": df_ent["pais_destino"].astype(str).str.title().str.strip(),
            "estado": df_ent["estado_destino"].astype(str).str.title().str.strip(),
            "municipio": municipios_norm,
            "lat": np.nan,
            "lon": np.nan,
            "distancia_km": pd.to_numeric(df_ent["distancia"], errors="coerce").fillna(0.0),
            "fecha_compra": pd.to_datetime(df_ent["tiempo_salida"], errors="coerce"),
            "preparacion_h": 0.0,
            "transporte_h": dur_h,
            "eta_estimado_h": eta_h,
            "duracion_real_h": dur_h,
        })
        return _finalizar_esquema(salida)
    except Exception:
        return pd.DataFrame(columns=COLUMNAS_MAESTRAS)


def obtener_dataset_maestro(ruta_data: str = "data") -> pd.DataFrame:
    """Unifica las 3 fuentes limpias en un solo DataFrame listo para analítica."""
    partes = [
        procesar_olist(ruta_data),
        procesar_dataco(f"{ruta_data}/DataCoSupplyChainDataset.csv"),
        procesar_skytrack(),
    ]
    validas = [df for df in partes if df is not None and not df.empty]
    if not validas:
        return pd.DataFrame(columns=COLUMNAS_MAESTRAS)

    return pd.concat(validas, ignore_index=True)