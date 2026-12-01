import pandas as pd
from src.etl_limpieza import COLUMNAS_MAESTRAS, _finalizar_esquema, _normalizar_ciudad


def test_normalizacion_ciudades():
    assert _normalizar_ciudad("  sao paulo ", "SP") == "São Paulo"
    assert _normalizar_ciudad("BOGOTA", "Cundinamarca") == "Bogotá"
    assert _normalizar_ciudad("LIBERTADOR", "DISTRITO CAPITAL") == "Libertador"
    assert _normalizar_ciudad("LIBERTADOR", "MERIDA") == "Libertador (Mérida)"


def test_finalizar_esquema_filtros_y_metricas():
    df_crudo = pd.DataFrame({
        "fuente": ["Olist", "Olist", "SkyTrack"],
        "pais": ["Brasil", "Brasil", "Venezuela"],
        "estado": ["SP", "SP", "Distrito Capital"],
        "municipio": ["São Paulo", "São Paulo", "Libertador"],
        "lat": [None, None, None],
        "lon": [None, None, None],
        "distancia_km": [45.0, 10.0, 9.4],
        "fecha_compra": ["2026-10-01 08:00:00", "2026-10-01 08:00:00", "2026-11-20 09:00:00"],
        "preparacion_h": [2.0, -4.0, 0.0],   # La fila 2 tiene tiempo negativo: debe borrarse
        "transporte_h": [10.0, 5.0, 0.53],
        "eta_estimado_h": [10.0, 10.0, 0.58],
        "duracion_real_h": [12.0, 5.0, 0.53],
    })

    limpio = _finalizar_esquema(df_crudo)

    assert list(limpio.columns) == COLUMNAS_MAESTRAS
    assert len(limpio) == 2
    assert not limpio[["lat", "lon"]].isna().any().any()

    # Fila 0: 12h real vs 10h ETA -> +2.0h de retraso
    assert limpio.loc[0, "desviacion_h"] == 2.0
    assert bool(limpio.loc[0, "en_retraso"]) is True

    # Fila 1: 0.53h real vs 0.58h ETA -> -0.05h (entregado a tiempo)
    assert limpio.loc[1, "desviacion_h"] == -0.05
    assert bool(limpio.loc[1, "en_retraso"]) is False


if __name__ == "__main__":
    test_normalizacion_ciudades()
    test_finalizar_esquema_filtros_y_metricas()
    print("Todas las pruebas del ETL pasaron correctamente.")