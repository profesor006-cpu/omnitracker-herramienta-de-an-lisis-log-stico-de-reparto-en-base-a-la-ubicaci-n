import streamlit as st
from streamlit_folium import st_folium
from src.data_provider import get_metricas_zonas, get_patrones_horarios, get_tiempos_logisticos
from src.maps import crear_heatmap_folium, crear_mapa_retrasos_plotly
from src.charts import (
    plot_ranking_zonas,
    plot_matriz_horarios,
    plot_preparacion_vs_transporte,
    plot_eta_vs_real,
)

st.set_page_config(
    page_title="Omnitracker | Grupo Sharkode",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Estilos CSS para modo oscuro con jerarquía de superficies y acentos luminosos
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
        }
        .hero-banner {
            background: linear-gradient(135deg, #1E293B 0%, #0F2942 55%, #164E63 100%);
            border: 1px solid rgba(56, 189, 248, 0.28);
            padding: 1.5rem 2rem;
            border-radius: 12px;
            color: #F8FAFC;
            margin-bottom: 1.25rem;
            box-shadow: 0 8px 24px rgba(2, 6, 23, 0.35);
        }
        .hero-badge {
            display: inline-block;
            background: rgba(56, 189, 248, 0.16);
            color: #7DD3FC;
            border: 1px solid rgba(56, 189, 248, 0.35);
            padding: 0.2rem 0.7rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            margin-bottom: 0.55rem;
        }
        .hero-title {
            font-size: 1.75rem;
            font-weight: 700;
            margin: 0;
            line-height: 1.2;
            color: #F8FAFC;
        }
        .hero-subtitle {
            font-size: 0.95rem;
            color: #CBD5E1;
            margin-top: 0.35rem;
            margin-bottom: 0;
        }
        /* Tarjetas KPI elevadas */
        [data-testid="stMetric"] {
            background-color: #1E293B;
            border: 1px solid #334155;
            border-left: 4px solid #38BDF8;
            border-radius: 10px;
            padding: 0.95rem 1.15rem;
            box-shadow: 0 4px 12px rgba(2, 6, 23, 0.25);
        }
        [data-testid="stMetricLabel"] {
            font-size: 0.85rem;
            color: #94A3B8;
            font-weight: 600;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.6rem;
            color: #F8FAFC;
            font-weight: 700;
        }
        /* Contenedores con borde (st.container(border=True)) */
        [data-testid="stVerticalBlockBorderWrapper"] > div {
            background-color: #1E293B;
            border-color: #334155 !important;
            border-radius: 12px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# Encabezado visual
st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-badge">GRUPO SHARKODE • ANALÍTICA LOGÍSTICA</div>
        <h1 class="hero-title">Omnitracker — Monitor de Desempeño de Reparto</h1>
        <p class="hero-subtitle">
            Comparativa geográfica y operativa en tiempo real: SkyTrack vs. Olist & DataCo Supply Chain
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Carga de datos desde la capa analítica
df_zonas_raw = get_metricas_zonas()
df_horarios_raw = get_patrones_horarios()
df_tiempos_raw = get_tiempos_logisticos()

# Barra lateral
with st.sidebar:
    st.markdown("### Panel de Control")
    st.caption("Filtra los indicadores para comparar el desempeño propio frente a benchmarks globales.")

    fuentes = ["Todas"] + sorted(df_zonas_raw["fuente"].unique().tolist())
    fuente_sel = st.selectbox("Fuente de datos", fuentes)

    paises = ["Todos"] + sorted(df_zonas_raw["pais"].unique().tolist())
    pais_sel = st.selectbox("País de destino", paises)

    st.divider()
    st.markdown("**Fuentes integradas**")
    st.markdown(
        "- **SkyTrack:** API propia en tiempo real\n"
        "- **Olist:** E-Commerce Brasil\n"
        "- **DataCo:** Supply Chain Global"
    )

# Aplicar filtros
df_zonas = df_zonas_raw.copy()
df_horarios = df_horarios_raw.copy()
df_tiempos = df_tiempos_raw.copy()

if fuente_sel != "Todas":
    df_zonas = df_zonas[df_zonas["fuente"] == fuente_sel]
    df_horarios = df_horarios[df_horarios["fuente"] == fuente_sel]
    df_tiempos = df_tiempos[df_tiempos["fuente"] == fuente_sel]

if pais_sel != "Todos":
    df_zonas = df_zonas[df_zonas["pais"] == pais_sel]

# Fila de KPIs principales
k1, k2, k3, k4 = st.columns(4)
k1.metric("Volumen Total de Envíos", f"{int(df_zonas['total_envios'].sum()):,}")
k2.metric("Zonas sin Cobertura (0)", f"{int((df_zonas['total_envios'] == 0).sum())} zonas")
k3.metric("Ratio Tiempo / Distancia", f"{df_zonas['ratio_tiempo_dist_h_km'].mean():.3f} h/km")
k4.metric("Tasa Media de Retrasos", f"{df_zonas['pct_retraso'].mean():.1f}%")

st.write("")

# Pestañas organizadas por objetivo de investigación
tab1, tab2, tab3 = st.tabs([
    "📍 Cobertura Geográfica y Densidad (P1, P2, P3, P5)",
    "🕒 Patrones Horarios y Días Pico (P4)",
    "⏱️ Tiempos, Preparación y Desviación ETA (P5, P6, P7)",
])

with tab1:
    with st.container(border=True):
        c_head, c_ctrl = st.columns([1.2, 1.8])
        with c_head:
            st.markdown("#### Mapa de Calor Operativo")
            st.caption("Cian: zonas activas • Gris: municipios registrados con 0 envíos.")
        with c_ctrl:
            metrica_mapa = st.radio(
                "Indicador de intensidad del mapa:",
                options=["total_envios", "ratio_tiempo_dist_h_km", "pct_retraso"],
                format_func=lambda x: {
                    "total_envios": "Volumen de envíos (P1 / P2)",
                    "ratio_tiempo_dist_h_km": "Ratio tiempo / distancia (P3)",
                    "pct_retraso": "Porcentaje de retrasos (P5)",
                }[x],
                horizontal=True,
            )

        col_mapa, col_rank = st.columns([1.25, 1])
        with col_mapa:
            st_folium(crear_heatmap_folium(df_zonas, metrica_mapa), use_container_width=True, height=430)
        with col_rank:
            st.pyplot(plot_ranking_zonas(df_zonas), use_container_width=True)

    with st.container(border=True):
        st.markdown("#### Impacto de Retrasos y Volumen por Ubicación (P5)")
        st.caption("El tamaño de cada círculo representa el volumen de envíos y el color indica el porcentaje de entregas fuera de fecha.")
        st.plotly_chart(crear_mapa_retrasos_plotly(df_zonas), use_container_width=True)

    with st.container(border=True):
        st.markdown("#### Detalle Tabular por Municipio y Región")
        st.dataframe(
            df_zonas[["fuente", "pais", "estado", "municipio", "total_envios", "distancia_prom_km", "ratio_tiempo_dist_h_km", "pct_retraso"]],
            use_container_width=True,
            hide_index=True,
            column_config={
                "fuente": "Fuente",
                "pais": "País",
                "estado": "Estado / Región",
                "municipio": "Municipio",
                "total_envios": st.column_config.NumberColumn("Envíos", format="%d"),
                "distancia_prom_km": st.column_config.NumberColumn("Distancia Prom. (km)", format="%.1f km"),
                "ratio_tiempo_dist_h_km": st.column_config.NumberColumn("Ratio (h/km)", format="%.3f"),
                "pct_retraso": st.column_config.ProgressColumn(
                    "% Retraso",
                    format="%.1f%%",
                    min_value=0,
                    max_value=100,
                ),
            },
        )

with tab2:
    with st.container(border=True):
        st.markdown("#### Demanda Logística por Día y Franja Horaria (P4)")
        st.caption("Identifica los momentos de mayor congestión operativa a partir de las marcas de tiempo de salida.")
        st.pyplot(plot_matriz_horarios(df_horarios), use_container_width=True)

with tab3:
    col_a, col_b = st.columns(2)
    with col_a:
        with st.container(border=True):
            st.markdown("#### Ciclo Interno vs. Tránsito (P6)")
            st.caption("En SkyTrack la preparación es 0 h porque la captura inicia al despachar el vehículo.")
            st.pyplot(plot_preparacion_vs_transporte(df_tiempos), use_container_width=True)
    with col_b:
        with st.container(border=True):
            st.markdown("#### Precisión de Promesa de Entrega (P5 y P7)")
            st.caption("Compara el tiempo estimado (ETA) frente a la duración real registrada al entregar.")
            st.pyplot(plot_eta_vs_real(df_tiempos), use_container_width=True)