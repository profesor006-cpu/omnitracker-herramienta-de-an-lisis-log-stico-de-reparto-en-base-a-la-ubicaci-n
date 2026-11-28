import folium
from folium.plugins import HeatMap
import plotly.express as px


def crear_heatmap_folium(df_zonas, columna_peso="total_envios"):
    """Preguntas 1, 2 y 3: Mapa de calor con OpenStreetMap en modo oscuro (sin API key)."""
    df_valid = df_zonas.dropna(subset=["lat", "lon"]).copy()
    if df_valid.empty:
        return folium.Map(location=[10.48, -66.90], zoom_start=5, tiles="OpenStreetMap")

    centro = [df_valid["lat"].mean(), df_valid["lon"].mean()]
    mapa = folium.Map(location=centro, zoom_start=4, tiles="OpenStreetMap")

    # Oscurece solo los mosaicos de OpenStreetMap sin afectar marcadores ni el HeatMap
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

    df_activos = df_valid[df_valid[columna_peso] > 0]
    if not df_activos.empty:
        heat_data = df_activos[["lat", "lon", columna_peso]].values.tolist()
        HeatMap(heat_data, radius=28, blur=18, max_zoom=10).add_to(mapa)

    for _, row in df_valid.iterrows():
        sin_envios = row["total_envios"] == 0
        color = "#64748B" if sin_envios else "#38BDF8"
        popup_txt = (
            f"<div style='font-family: sans-serif; font-size: 12px; color: #0F172A;'>"
            f"<b>{row['municipio']} ({row['estado']})</b><br>"
            f"Fuente: <b>{row['fuente']}</b><br>"
            f"Envíos: <b>{row['total_envios']:,}</b><br>"
            f"Ratio tiempo/dist: {row['ratio_tiempo_dist_h_km']:.3f} h/km<br>"
            f"Retrasos: {row['pct_retraso']:.1f}%"
            f"</div>"
        )
        folium.CircleMarker(
            location=[row["lat"], row["lon"]],
            radius=6 if sin_envios else 8,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.9,
            popup=folium.Popup(popup_txt, max_width=240),
            tooltip=f"{row['municipio']} ({row['fuente']}): {row['total_envios']:,} envíos",
        ).add_to(mapa)

    return mapa


def crear_mapa_retrasos_plotly(df_zonas):
    """Pregunta 5: Mapa interactivo con OpenStreetMap (sin API key)."""
    df_valid = df_zonas.dropna(subset=["lat", "lon"]).copy()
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