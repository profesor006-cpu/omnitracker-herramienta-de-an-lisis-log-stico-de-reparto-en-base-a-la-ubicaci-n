import pandas as pd
import numpy as np

def get_metricas_zonas() -> pd.DataFrame:
    """Simula el cruce de municipios/estados con envios (incluye zonas con 0 envios)."""
    return pd.DataFrame([
        # SkyTrack (Venezuela - mapeado desde tabla envios + municipios)
        {"fuente": "SkyTrack", "pais": "Venezuela", "estado": "Distrito Capital", "municipio": "Libertador", "lat": 10.4806, "lon": -66.9036, "total_envios": 420, "distancia_prom_km": 12.5, "ratio_tiempo_dist_h_km": 0.08, "pct_retraso": 7.1},
        {"fuente": "SkyTrack", "pais": "Venezuela", "estado": "Miranda", "municipio": "Chacao", "lat": 10.4958, "lon": -66.8537, "total_envios": 310, "distancia_prom_km": 8.2, "ratio_tiempo_dist_h_km": 0.09, "pct_retraso": 5.4},
        {"fuente": "SkyTrack", "pais": "Venezuela", "estado": "Carabobo", "municipio": "Valencia", "lat": 10.1620, "lon": -68.0077, "total_envios": 95, "distancia_prom_km": 165.0, "ratio_tiempo_dist_h_km": 0.02, "pct_retraso": 18.9},
        {"fuente": "SkyTrack", "pais": "Venezuela", "estado": "Zulia", "municipio": "Maracaibo", "lat": 10.6427, "lon": -71.6125, "total_envios": 40, "distancia_prom_km": 705.0, "ratio_tiempo_dist_h_km": 0.018, "pct_retraso": 25.0},
        {"fuente": "SkyTrack", "pais": "Venezuela", "estado": "Mérida", "municipio": "Libertador (Mérida)", "lat": 8.5897, "lon": -71.1561, "total_envios": 0, "distancia_prom_km": 0.0, "ratio_tiempo_dist_h_km": 0.0, "pct_retraso": 0.0},
        # Olist (Brasil)
        {"fuente": "Olist", "pais": "Brasil", "estado": "SP", "municipio": "São Paulo", "lat": -23.5505, "lon": -46.6333, "total_envios": 15400, "distancia_prom_km": 45.0, "ratio_tiempo_dist_h_km": 1.40, "pct_retraso": 5.8},
        {"fuente": "Olist", "pais": "Brasil", "estado": "RJ", "municipio": "Rio de Janeiro", "lat": -22.9068, "lon": -43.1729, "total_envios": 6800, "distancia_prom_km": 430.0, "ratio_tiempo_dist_h_km": 0.45, "pct_retraso": 12.3},
        {"fuente": "Olist", "pais": "Brasil", "estado": "RR", "municipio": "Boa Vista", "lat": 2.8235, "lon": -60.6758, "total_envios": 42, "distancia_prom_km": 3300.0, "ratio_tiempo_dist_h_km": 0.19, "pct_retraso": 31.0},
        # DataCo (Global)
        {"fuente": "DataCo", "pais": "Colombia", "estado": "Cundinamarca", "municipio": "Bogotá", "lat": 4.7110, "lon": -74.0721, "total_envios": 2150, "distancia_prom_km": 520.0, "ratio_tiempo_dist_h_km": 0.22, "pct_retraso": 14.6},
        {"fuente": "DataCo", "pais": "México", "estado": "CDMX", "municipio": "Ciudad de México", "lat": 19.4326, "lon": -99.1332, "total_envios": 3400, "distancia_prom_km": 380.0, "ratio_tiempo_dist_h_km": 0.25, "pct_retraso": 11.2},
    ])

def get_patrones_horarios() -> pd.DataFrame:
    """Simula conteos por dia_semana y hora extraidos de timestamp_salida."""
    rng = np.random.default_rng(42)
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    rows = []
    for fuente, escala in [("SkyTrack", 15), ("Olist", 350), ("DataCo", 120)]:
        for d_idx, d_nom in enumerate(dias):
            for h in range(24):
                pico = 2.2 if (9 <= h <= 17 and d_idx < 5) else 0.6
                rows.append({
                    "fuente": fuente,
                    "dia_semana": d_idx,
                    "dia_nombre": d_nom,
                    "hora": h,
                    "total_envios": int(rng.poisson(escala * pico)),
                })
    return pd.DataFrame(rows)

def get_tiempos_logisticos() -> pd.DataFrame:
    """Simula tiempos en horas (SkyTrack convertido desde eta_estimado_seg y duracion_real_seg)."""
    return pd.DataFrame([
        {"fuente": "SkyTrack", "zona": "Distrito Capital", "preparacion_prom_h": 0.0, "transporte_prom_h": 1.05, "eta_estimado_prom_h": 0.95, "duracion_real_prom_h": 1.05, "desviacion_prom_h": 0.10, "pct_retraso": 7.1},
        {"fuente": "SkyTrack", "zona": "Carabobo", "preparacion_prom_h": 0.0, "transporte_prom_h": 3.40, "eta_estimado_prom_h": 2.80, "duracion_real_prom_h": 3.40, "desviacion_prom_h": 0.60, "pct_retraso": 18.9},
        {"fuente": "Olist", "zona": "SP", "preparacion_prom_h": 58.0, "transporte_prom_h": 152.0, "eta_estimado_prom_h": 430.0, "duracion_real_prom_h": 210.0, "desviacion_prom_h": -220.0, "pct_retraso": 5.8},
        {"fuente": "Olist", "zona": "RJ", "preparacion_prom_h": 64.0, "transporte_prom_h": 248.0, "eta_estimado_prom_h": 510.0, "duracion_real_prom_h": 312.0, "desviacion_prom_h": -198.0, "pct_retraso": 12.3},
        {"fuente": "DataCo", "zona": "Bogotá", "preparacion_prom_h": 42.0, "transporte_prom_h": 74.0, "eta_estimado_prom_h": 96.0, "duracion_real_prom_h": 116.0, "desviacion_prom_h": 20.0, "pct_retraso": 14.6},
        {"fuente": "DataCo", "zona": "CDMX", "preparacion_prom_h": 38.0, "transporte_prom_h": 62.0, "eta_estimado_prom_h": 96.0, "duracion_real_prom_h": 100.0, "desviacion_prom_h": 4.0, "pct_retraso": 11.2},
    ])