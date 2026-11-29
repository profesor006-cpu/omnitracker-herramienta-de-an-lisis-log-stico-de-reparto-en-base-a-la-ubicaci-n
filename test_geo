import pandas as pd
from src.geo_utils import (
    obtener_coordenadas,
    calcular_distancia_haversine,
    calcular_ratio_tiempo_distancia,
    listar_zonas_sin_envios,
)

lat1, lon1 = obtener_coordenadas("Libertador")
lat2, lon2 = obtener_coordenadas("Chacao")
print("Distancia Libertador -> Chacao (km):", calcular_distancia_haversine(lat1, lon1, lat2, lon2))

df_prueba = pd.DataFrame([
    {"municipio": "Libertador", "tiempo_real_h": 1.2, "distancia_km": 12.0},
    {"municipio": "Chacao", "tiempo_real_h": 0.9, "distancia_km": 6.0},
])
print("\nRatio tiempo/distancia:")
print(calcular_ratio_tiempo_distancia(df_prueba))

df_envios_prueba = pd.DataFrame([{"municipio_destino": "Libertador"}])
print("\nZonas sin envíos:", listar_zonas_sin_envios(df_envios_prueba, zonas_catalogo=["Libertador", "Chacao", "Valencia"]))
