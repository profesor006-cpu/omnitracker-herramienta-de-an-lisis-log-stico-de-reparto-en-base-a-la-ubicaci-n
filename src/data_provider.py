import pandas as pd
import streamlit as st
from src.etl_limpieza import obtener_dataset_maestro
from src.motor_metricas import (
    calcular_metricas_zonas,
    calcular_patrones_horarios,
    calcular_tiempos_logisticos,
)


@st.cache_data(ttl=120, show_spinner="Cargando y unificando datasets logísticos...")
def _cargar_dataset_maestro_cacheado() -> pd.DataFrame:
    return obtener_dataset_maestro(ruta_data="data")


def limpiar_cache_analitica():
    """Fuerza recarga de datos desde Supabase y archivos CSV locales."""
    _cargar_dataset_maestro_cacheado.clear()


def get_resumen_fuentes() -> dict:
    """Indica cuántos registros limpios cargó cada fuente activa."""
    df = _cargar_dataset_maestro_cacheado()
    if df.empty:
        return {}
    return df["fuente"].value_counts().to_dict()


def get_metricas_zonas() -> pd.DataFrame:
    return calcular_metricas_zonas(_cargar_dataset_maestro_cacheado())


def get_patrones_horarios() -> pd.DataFrame:
    return calcular_patrones_horarios(_cargar_dataset_maestro_cacheado())


def get_tiempos_logisticos() -> pd.DataFrame:
    return calcular_tiempos_logisticos(_cargar_dataset_maestro_cacheado())