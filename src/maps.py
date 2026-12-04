import folium
from folium.plugins import HeatMap
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def crear_heatmap_folium(df_zonas, columna_peso="total_envios"):
    """Preguntas 1, 2 y 3: Mapa de calor con OpenStreetMap en modo oscuro (sin API key)."""
    if df_zonas is None or df_zonas.empty:
        mapa = folium.Map(location=[10.48, -66.90], zoom_start=5, tiles="OpenStreetMap")
    else:
        df_valid = df_zonas.dropna(subset=["lat", "lon"]).copy()
        df_activos_all = df_valid[df_valid["total_envios"] > 0].copy()

        if df_activos_all.empty:
            centro = (
                [df_valid["lat"].mean(), df_valid["lon"].mean()]
                if not df_valid.empty
                else [10.48, -66.90]
            )
            mapa = folium.Map(location=centro, zoom_start=4, tiles="OpenStreetMap")
        else:
            centro = [df_activos_all["lat"].mean(), df_activos_all["lon"].mean()]
            mapa = folium.Map(location=centro, zoom_start=4, tiles="OpenStreetMap")

            peso_raw = pd.to_numeric(
                df_activos_all.get(columna_peso, df_activos_all["total_envios"]),
                errors="coerce",
            ).fillna(0.0)
            df_activos_all = df_activos_all[peso_raw > 0].copy()
            peso_raw = peso_raw.loc[df_activos_all.index]

            if not df_activos_all.empty:
                # Escala comprimida para dar visibilidad tenue a los volúmenes bajos
                log_vals = np.log1p(peso_raw.to_numpy(dtype=float))
                min_l, max_l = float(np.min(log_vals)), float(np.max(log_vals))
                if max_l > min_l:
                    norm_vals = 0.14 + 0.86 * ((log_vals - min_l) / (max_l - min_l))
                else:
                    norm_vals = np.full_like(log_vals, 0.45)

                df_activos_all["_peso_heat"] = norm_vals
                df_heat = df_activos_all.nlargest(800, "_peso_heat")
                heat_data = df_heat[["lat", "lon", "_peso_heat"]].values.tolist()

                HeatMap(
                    heat_data,
                    min_opacity=0.12,
                    radius=26,
                    blur=18,
                    max_zoom=10,
                ).add_to(mapa)

                # Marcadores detallados solo para zonas con envíos > 0 (sin puntos grises en 0)
                top_marcadores = df_activos_all.nlargest(60, "total_envios")
                max_env = max(float(df_activos_all["total_envios"].max()), 1.0)

                for _, row in top_marcadores.iterrows():
                    env_val = float(row["total_envios"])
                    ratio_vol = np.sqrt(env_val / max_env)
                    radio = float(np.clip(4.0 + ratio_vol * 5.5, 4.0, 9.5))
                    opacidad = float(np.clip(0.30 + ratio_vol * 0.62, 0.30, 0.92))

                    popup_txt = (
                        f"<div style='font-family: sans-serif; font-size: 12px; color: #0F172A;'>"
                        f"<b>{row['municipio']} ({row['estado']})</b><br>"
                        f"Fuente: <b>{row['fuente']}</b><br>"
                        f"Envíos: <b>{int(row['total_envios']):,}</b><br>"
                        f"Ratio tiempo/dist: {row['ratio_tiempo_dist_h_km']:.3f} h/km<br>"
                        f"Retrasos: {row['pct_retraso']:.1f}%"
                        f"</div>"
                    )
                    folium.CircleMarker(
                        location=[row["lat"], row["lon"]],
                        radius=radio,
                        color="#38BDF8",
                        weight=1.2,
                        fill=True,
                        fill_color="#38BDF8",
                        fill_opacity=opacidad,
                        popup=folium.Popup(popup_txt, max_width=240),
                        tooltip=f"{row['municipio']} ({row['fuente']}): {int(row['total_envios']):,} envíos",
                    ).add_to(mapa)

    estilo_oscuro = folium.Element(
        """
        <style>
            .leaflet-tile-pane {
                filter: invert(100%) hue-rotate(180deg) brightness(92%) contrast(90%);
            }
        </style>
        """
    )
    mapa.get_root().html.add_child(estilo_oscuro)
    return mapa


def crear_mapa_retrasos_plotly(df_zonas):
    """Pregunta 5: Mapa interactivo sobre OpenStreetMap (sin API key)."""
    if df_zonas is None or df_zonas.empty:
        fig = go.Figure()
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=350,
            annotations=[
                dict(
                    text="Sin datos geográficos para mostrar",
                    xref="paper",
                    yref="paper",
                    showarrow=False,
                    font=dict(color="#94A3B8", size=14),
                )
            ],
        )
        return fig

    df_valid = df_zonas.dropna(subset=["lat", "lon"]).copy()
    df_valid = df_valid[df_valid["total_envios"] > 0].nlargest(150, "total_envios")
    if df_valid.empty:
        df_valid = df_zonas.dropna(subset=["lat", "lon"]).nlargest(150, "total_envios").copy()

    centro = (
        {"lat": df_valid["lat"].mean(), "lon": df_valid["lon"].mean()}
        if not df_valid.empty
        else {"lat": 10.48, "lon": -66.90}
    )

    fig = px.scatter_map(
        df_valid,
        lat="lat",
        lon="lon",
        size="total_envios",
        color="pct_retraso",
        hover_name="municipio",
        hover_data={
            "fuente": True,
            "estado": True,
            "total_envios": ":,",
            "ratio_tiempo_dist_h_km": ":.3f",
            "pct_retraso": ":.1f",
            "lat": False,
            "lon": False,
        },
        color_continuous_scale="YlOrRd",
        size_max=32,
        center=centro,
        zoom=3.5,
        map_style="open-street-map",
        labels={
            "pct_retraso": "% Retraso",
            "total_envios": "Envíos",
            "ratio_tiempo_dist_h_km": "Ratio (h/km)",
            "fuente": "Fuente",
            "estado": "Estado/Región",
        },
    )
    fig.update_layout(
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="sans-serif", color="#F1F5F9"),
        height=420,
    )
    return fig