import time
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from src.data_provider import (
    get_metricas_zonas,
    get_patrones_horarios,
    get_tiempos_logisticos,
    get_resumen_fuentes,
    limpiar_cache_analitica,
)
from src.maps import crear_heatmap_folium, crear_mapa_retrasos_plotly
from src.charts import (
    plot_ranking_zonas,
    plot_matriz_horarios,
    plot_preparacion_vs_transporte,
    plot_eta_vs_real,
)
from src.geo_utils import obtener_coordenadas, calcular_distancia_haversine
from src.operations_provider import (
    ESTADOS_VEHICULO,
    TIPOS_VEHICULO,
    UMBRAL_EXTRAVIO_MIN,
    minutos_a_dhms,
    formatear_dhms,
    obtener_paises,
    obtener_estados,
    obtener_municipios,
    autenticar_usuario,
    registrar_cliente,
    registrar_operador,
    listar_clientes,
    obtener_flota,
    agregar_vehiculo,
    actualizar_estado_vehiculo,
    obtener_envios,
    estimar_eta_ruta,
    despachar_envio,
    confirmar_recepcion_cliente,
    confirmar_retorno_base,
    verificar_extraviados,
    obtener_promedios_eta_historicos,
    calcular_minutos_transcurridos,
)

st.set_page_config(
    page_title="Omnitracker | Grupo Sharkode",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2rem;
        }
        .hero-banner {
            background: linear-gradient(135deg, #1E293B 0%, #0F2942 55%, #164E63 100%);
            border: 1px solid rgba(56, 189, 248, 0.28);
            padding: 1.4rem 1.8rem;
            border-radius: 12px;
            color: #F8FAFC;
            margin-bottom: 1.2rem;
            box-shadow: 0 8px 24px rgba(2, 6, 23, 0.35);
        }
        .hero-badge {
            display: inline-block;
            background: rgba(56, 189, 248, 0.16);
            color: #7DD3FC;
            border: 1px solid rgba(56, 189, 248, 0.35);
            padding: 0.2rem 0.7rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            margin-bottom: 0.5rem;
        }
        .hero-title {
            font-size: 1.7rem;
            font-weight: 700;
            margin: 0;
            line-height: 1.2;
            color: #F8FAFC;
        }
        .hero-subtitle {
            font-size: 0.92rem;
            color: #CBD5E1;
            margin-top: 0.35rem;
            margin-bottom: 0;
        }
        [data-testid="stMetric"] {
            background-color: #1E293B;
            border: 1px solid #334155;
            border-left: 4px solid #38BDF8;
            border-radius: 10px;
            padding: 0.9rem 1.1rem;
            box-shadow: 0 4px 12px rgba(2, 6, 23, 0.25);
        }
        [data-testid="stMetricLabel"] {
            font-size: 0.84rem;
            color: #94A3B8;
            font-weight: 600;
        }
        [data-testid="stMetricValue"] {
            font-size: clamp(1.1rem, 1.45vw, 1.45rem);
            color: #F8FAFC;
            font-weight: 700;
        }
        .eta-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 0.75rem;
            margin-top: 0.4rem;
        }
        .eta-box {
            background-color: #0F172A;
            border: 1px solid #334155;
            border-top: 3px solid #38BDF8;
            border-radius: 10px;
            padding: 0.75rem 0.5rem;
            text-align: center;
        }
        .eta-num {
            font-size: 1.55rem;
            font-weight: 700;
            color: #F8FAFC;
            line-height: 1.1;
        }
        .eta-lbl {
            font-size: 0.75rem;
            color: #94A3B8;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-top: 0.25rem;
        }
        [data-testid="stVerticalBlockBorderWrapper"] > div {
            background-color: #1E293B;
            border-color: #334155 !important;
            border-radius: 12px;
        }
        [data-stale="true"] {
            opacity: 1 !important;
            transition: none !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def render_banner(subtitulo: str, badge: str = "GRUPO SHARKODE • PLATAFORMA LOGÍSTICA"):
    st.markdown(
        f"""
        <div class="hero-banner">
            <div class="hero-badge">{badge}</div>
            <h1 class="hero-title">Omnitracker — Gestión y Analítica de Reparto</h1>
            <p class="hero-subtitle">{subtitulo}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _selector_ubicacion_supabase(prefijo: str, pais_default: str = "VENEZUELA"):
    """Renderiza selectores dependientes País -> Estado -> Municipio desde Supabase."""
    paises = obtener_paises()
    if not paises:
        st.warning("No se pudo cargar el catálogo de países desde Supabase. Verifica tu archivo .env.")
        return "", "", ""

    idx_pais = paises.index(pais_default) if pais_default in paises else 0
    c1, c2, c3 = st.columns(3)
    pais_sel = c1.selectbox("País", paises, index=idx_pais, key=f"{prefijo}_pais")
    estados = obtener_estados(pais_sel)
    edo_sel = c2.selectbox("Estado", estados, key=f"{prefijo}_edo") if estados else ""
    municipios = obtener_municipios(pais_sel, edo_sel) if edo_sel else []
    muni_sel = c3.selectbox("Municipio", municipios, key=f"{prefijo}_muni") if municipios else ""
    return pais_sel, edo_sel, muni_sel


def _tipo_vehiculo_texto(id_vehiculo, mapa_vehiculos: dict) -> str:
    veh = mapa_vehiculos.get(id_vehiculo)
    if not veh:
        return "VEHÍCULO"
    tipo = str(veh.get("tipo_vehiculo") or "VEHÍCULO").strip().upper()
    return tipo or "VEHÍCULO"


def _etiqueta_vehiculo(id_vehiculo, mapa_vehiculos: dict) -> str:
    veh = mapa_vehiculos.get(id_vehiculo)
    if not veh:
        return f"Unidad #{id_vehiculo}"
    tipo = _tipo_vehiculo_texto(id_vehiculo, mapa_vehiculos)
    modelo = str(veh.get("modelo") or "").strip()
    if modelo:
        return f"#{id_vehiculo} • {tipo} ({modelo})"
    return f"#{id_vehiculo} • {tipo}"


# ==============================================================================
# VISTA 1: ACCESO Y REGISTRO (SUPABASE)
# ==============================================================================
def render_login_registro():
    render_banner("Control operativo en tiempo real conectado a Supabase SQL y analítica comparada (Olist & DataCo)")

    _, col_centro, _ = st.columns([0.8, 2.0, 0.8])
    with col_centro:
        with st.container(border=True):
            tab_login, tab_reg = st.tabs(["🔐 Iniciar Sesión", "📝 Registrar Nueva Cuenta"])

            with tab_login:
                rol_login = st.radio("Tipo de cuenta:", ["Cliente", "Operador"], horizontal=True, key="rol_login")
                with st.form("form_login"):
                    placeholder_id = "CLI-001" if rol_login == "Cliente" else "OPE-001"
                    user_id = st.text_input("ID de Usuario", placeholder=placeholder_id)
                    contrasena = st.text_input("Contraseña", type="password", placeholder="••••")
                    token = ""
                    if rol_login == "Operador":
                        token = st.text_input("Token de Seguridad Empresarial", type="password", placeholder="SKYTRACK2026")

                    if st.form_submit_button("Ingresar al Sistema", type="primary", use_container_width=True):
                        ok, msg, usuario = autenticar_usuario(rol_login, user_id, contrasena, token)
                        if ok:
                            st.session_state["usuario_actual"] = usuario
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

            with tab_reg:
                rol_reg = st.radio("Cuenta a registrar:", ["Cliente", "Operador"], horizontal=True, key="rol_reg")
                if rol_reg == "Cliente":
                    c1, c2 = st.columns(2)
                    new_id = c1.text_input("Nuevo ID de Cliente", placeholder="CLI-003", key="reg_cli_id")
                    new_nombre = c2.text_input("Nombre Completo", placeholder="Ej. Luis Ramírez", key="reg_cli_nom")
                    new_pass = st.text_input("Contraseña", type="password", key="reg_cli_pass")

                    pais_sel, edo_sel, muni_sel = _selector_ubicacion_supabase("reg_cli")
                    direccion = st.text_input("Dirección Exacta", placeholder="Av. Principal, Edif. Sol, Piso 2", key="reg_cli_dir")

                    if st.button("Crear Cuenta de Cliente", type="primary", use_container_width=True):
                        ok, msg = registrar_cliente(new_id, new_nombre, new_pass, pais_sel, edo_sel, muni_sel, direccion)
                        if ok:
                            limpiar_cache_analitica()
                            st.success(msg)
                        else:
                            st.error(msg)
                else:
                    with st.form("form_reg_operador"):
                        token_op = st.text_input("Token de Seguridad Empresarial", type="password", placeholder="SKYTRACK2026")
                        c1, c2 = st.columns(2)
                        new_op_id = c1.text_input("Nuevo ID de Operador", placeholder="OPE-001")
                        new_op_nom = c2.text_input("Nombre del Operador")
                        new_op_pass = st.text_input("Contraseña", type="password")

                        if st.form_submit_button("Crear Cuenta de Operador", type="primary", use_container_width=True):
                            ok, msg = registrar_operador(new_op_id, new_op_nom, new_op_pass, token_op)
                            if ok:
                                st.success(msg)
                            else:
                                st.error(msg)


# ==============================================================================
# VISTA 2: PANEL DEL CLIENTE (SUPABASE EN VIVO)
# ==============================================================================
def render_panel_cliente(cliente: dict):
    render_banner(
        f"Bienvenido/a, {cliente['nombre']} • Zona registrada: {cliente['municipio']}, {cliente['estado']} ({cliente['pais']})",
        badge=f"PORTAL CLIENTE • {cliente['id']}",
    )

    mis_envios = obtener_envios(id_cliente=cliente["id"])
    flota = obtener_flota()
    mapa_vehiculos = {v["id_vehiculo"]: v for v in flota}

    en_camino = [e for e in mis_envios if str(e.get("estado_envio", "")).upper() == "EN CAMINO"]
    entregados = [e for e in mis_envios if str(e.get("estado_envio", "")).upper() == "ENTREGADO"]

    etas_en_camino = [
        float(e["eta_estimado_min"])
        for e in en_camino
        if e.get("eta_estimado_min") is not None
    ]
    etas_entregados = [
        float(e["eta_estimado_min"])
        for e in entregados
        if e.get("eta_estimado_min") is not None
    ]

    if etas_en_camino:
        env_activo = en_camino[0]
        eta_actual = etas_en_camino[0]
        tipo_veh = _tipo_vehiculo_texto(env_activo.get("id_vehiculo"), mapa_vehiculos)
        etiqueta_kpi_eta = f"Tiempo aproximado en {tipo_veh}"
        origen_eta_desc = f"Tiempo aproximado en {tipo_veh} para tu envío activo #{env_activo['id_envio']}."
    elif etas_entregados:
        env_ref = entregados[0]
        eta_actual = sum(etas_entregados) / len(etas_entregados)
        tipo_veh = _tipo_vehiculo_texto(env_ref.get("id_vehiculo"), mapa_vehiculos)
        etiqueta_kpi_eta = f"Tiempo aproximado en {tipo_veh}"
        origen_eta_desc = f"Promedio de tus envíos entregados en {tipo_veh}."
    else:
        eta_actual = estimar_eta_ruta(
            None,
            cliente["pais"],
            cliente["estado"],
            cliente["municipio"],
            cliente["pais"],
            cliente["estado"],
            cliente["municipio"],
        )
        etiqueta_kpi_eta = "Tiempo aproximado a tu localización"
        origen_eta_desc = "Calculado desde Supabase (Municipio → Estado → País)."

    eta_desglose = minutos_a_dhms(eta_actual)
    eta_texto = eta_desglose["texto"] if eta_desglose else "N/A"

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Mis Envíos Totales", len(mis_envios))
    k2.metric("Paquetes en Camino", len(en_camino))
    k3.metric("Paquetes Entregados", len(entregados))
    k4.metric(etiqueta_kpi_eta, eta_texto)

    st.write("")
    tab1, tab2, tab3 = st.tabs([
        "📦 Estado de Mis Envíos",
        "📬 Confirmar 'Recibí mi Paquete'",
        "⏱️ Tiempo Aproximado de Entrega",
    ])

    with tab1:
        with st.container(border=True):
            st.markdown("#### Historial y Seguimiento en Tiempo Real")
            if not mis_envios:
                st.info("Aún no tienes envíos registrados a tu nombre.")
            else:
                filas = []
                for e in mis_envios:
                    est = str(e.get("estado_envio", "")).upper()
                    eta_val = e.get("eta_estimado_min")
                    veh_txt = _etiqueta_vehiculo(e.get("id_vehiculo"), mapa_vehiculos)
                    tipo_fila = _tipo_vehiculo_texto(e.get("id_vehiculo"), mapa_vehiculos)

                    if est == "ENTREGADO":
                        detalle = f"Entregado en {formatear_dhms(e.get('duracion_real_min'))}"
                    elif est == "EN CAMINO":
                        trans = calcular_minutos_transcurridos(e.get("tiempo_salida"))
                        if trans is not None:
                            detalle = f"En ruta: {formatear_dhms(trans)}"
                        else:
                            detalle = "En ruta"
                    else:
                        detalle = est

                    filas.append({
                        "ID Envío": e["id_envio"],
                        "Vehículo": veh_txt,
                        "Origen": f"{e.get('municipio_origen')}, {e.get('estado_origen')}",
                        "Destino": f"{e.get('municipio_destino')}, {e.get('estado_destino')}",
                        "Estado": est,
                        f"Tiempo aproximado en {tipo_fila}": formatear_dhms(eta_val),
                        "Tiempo Transcurrido / Real": detalle,
                    })
                st.dataframe(pd.DataFrame(filas), use_container_width=True, hide_index=True)

    with tab2:
        with st.container(border=True):
            st.markdown("#### Confirmar Recepción de Envío Activo")
            st.caption("Al confirmar la recepción, Supabase registra la hora exacta, calcula la duración real y pasa la unidad a RETORNANDO.")
            if not en_camino:
                st.info("No tienes ningún paquete 'EN CAMINO' pendiente por confirmar.")
            else:
                opciones = {}
                for e in en_camino:
                    trans = calcular_minutos_transcurridos(e.get("tiempo_salida"))
                    txt_t = f"{formatear_dhms(trans)} en ruta" if trans is not None else "En ruta"
                    veh_txt = _etiqueta_vehiculo(e.get("id_vehiculo"), mapa_vehiculos)
                    opciones[f"Envío #{e['id_envio']} — {veh_txt} ({txt_t})"] = e["id_envio"]

                seleccion = st.selectbox("Selecciona el paquete que acabas de recibir:", list(opciones.keys()))
                if st.button("✅ Confirmar 'Recibí mi Paquete'", type="primary"):
                    ok, msg = confirmar_recepcion_cliente(opciones[seleccion])
                    if ok:
                        limpiar_cache_analitica()
                        st.success(msg)
                        time.sleep(0.8)
                        st.rerun()
                    else:
                        st.error(msg)

    with tab3:
        with st.container(border=True):
            st.markdown("#### Cálculo de Tiempo Aproximado (Política en Cascada)")
            c1, c2 = st.columns([1, 1.4])
            with c1:
                st.markdown(f"**País:** {cliente['pais']}")
                st.markdown(f"**Estado:** {cliente['estado']}")
                st.markdown(f"**Municipio:** {cliente['municipio']}")
                st.markdown(f"**Dirección:** {cliente['direccion']}")
            with c2:
                st.markdown(f"**{etiqueta_kpi_eta}**")
                if eta_desglose:
                    st.markdown(
                        f"""
                        <div class="eta-grid">
                            <div class="eta-box">
                                <div class="eta-num">{eta_desglose['dias']}</div>
                                <div class="eta-lbl">Días</div>
                            </div>
                            <div class="eta-box">
                                <div class="eta-num">{eta_desglose['horas']:02d}</div>
                                <div class="eta-lbl">Horas</div>
                            </div>
                            <div class="eta-box">
                                <div class="eta-num">{eta_desglose['minutos']:02d}</div>
                                <div class="eta-lbl">Minutos</div>
                            </div>
                            <div class="eta-box">
                                <div class="eta-num">{eta_desglose['segundos']:02d}</div>
                                <div class="eta-lbl">Segundos</div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                else:
                    st.info("Tiempo aproximado no disponible.")
                st.caption(f"Formato compacto: `{eta_texto}` • {origen_eta_desc}")


# ==============================================================================
# VISTA 3: PANEL DE OPERADOR / ADMIN (ANALÍTICA REAL + OPERACIONES SUPABASE)
# ==============================================================================
@st.fragment
def _render_tarjeta_heatmap(df_zonas: pd.DataFrame, fuente_sel: str, pais_sel: str):
    with st.container(border=True):
        c_head, c_ctrl = st.columns([1.2, 1.8])
        with c_head:
            st.markdown("#### Mapa de Calor Operativo")
            st.caption("Zonas activas con escala ajustada para resaltar también volúmenes bajos de forma tenue.")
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
            with st.spinner("Cargando mapa de calor..."):
                st_folium(
                    crear_heatmap_folium(df_zonas, metrica_mapa),
                    use_container_width=True,
                    height=430,
                    returned_objects=[],
                    key=f"heatmap_{fuente_sel}_{pais_sel}_{metrica_mapa}",
                )
        with col_rank:
            st.pyplot(plot_ranking_zonas(df_zonas), use_container_width=True)


def render_panel_operador(operador: dict, fuente_sel: str, pais_sel: str):
    render_banner(
        f"Operador activo: {operador['nombre']} • Control de flota en Supabase y analítica comparada",
        badge=f"PANEL ADMINISTRADOR • {operador['id']}",
    )

    df_zonas = get_metricas_zonas()
    df_horarios = get_patrones_horarios()
    df_tiempos = get_tiempos_logisticos()

    if not df_zonas.empty and fuente_sel != "Todas":
        df_zonas = df_zonas[df_zonas["fuente"] == fuente_sel]
    if not df_horarios.empty and fuente_sel != "Todas":
        df_horarios = df_horarios[df_horarios["fuente"] == fuente_sel]
    if not df_tiempos.empty and fuente_sel != "Todas":
        df_tiempos = df_tiempos[df_tiempos["fuente"] == fuente_sel]
    if not df_zonas.empty and pais_sel != "Todos":
        df_zonas = df_zonas[df_zonas["pais"] == pais_sel]

    flota = obtener_flota()
    unidades_disp = sum(1 for v in flota if str(v.get("estadooperativo", "")).upper() == "DISPONIBLE")

    total_env_kpi = int(df_zonas["total_envios"].sum()) if not df_zonas.empty else 0
    zonas_cero_kpi = int((df_zonas["total_envios"] == 0).sum()) if not df_zonas.empty else 0
    ratio_kpi = float(df_zonas["ratio_tiempo_dist_h_km"].mean()) if not df_zonas.empty else 0.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Volumen Total Analizado", f"{total_env_kpi:,}")
    k2.metric("Zonas sin Cobertura (0)", f"{zonas_cero_kpi} zonas")
    k3.metric("Ratio Tiempo / Distancia", f"{ratio_kpi:.3f} h/km")
    k4.metric("Unidades Disponibles (SQL)", f"{unidades_disp} / {len(flota)}")

    st.write("")
    tab_bi, tab_despacho, tab_flota, tab_clientes, tab_hist = st.tabs([
        "📊 Analítica y Mapas (7 Preguntas)",
        "📦 Despachar Envío",
        "🚁 Flota en Tiempo Real y Alertas",
        "👥 Gestión de Clientes",
        "🗂️ Historial y Tiempos Promedio",
    ])

    # --- PESTAÑA 1: DASHBOARD ANALÍTICO OMNITRACKER ---
    with tab_bi:
        if df_zonas.empty:
            st.info(
                "Aún no hay envíos ENTREGADOS en Supabase ni archivos CSV de Olist/DataCo en la carpeta `data/`. "
                "Completa una entrega en SkyTrack o coloca los CSV de Kaggle en `data/` y pulsa **Actualizar Datos** en la barra lateral."
            )

        sub1, sub2, sub3 = st.tabs([
            "📍 Cobertura y Mapas de Calor (P1, P2, P3, P5)",
            "🕒 Horarios y Días Pico (P4)",
            "⏱️ Preparación, Transporte y Desviación de Tiempo (P5, P6, P7)",
        ])

        with sub1:
            _render_tarjeta_heatmap(df_zonas, fuente_sel, pais_sel)

            with st.container(border=True):
                st.markdown("#### Impacto de Retrasos y Volumen por Ubicación (P5)")
                st.plotly_chart(crear_mapa_retrasos_plotly(df_zonas), use_container_width=True)

            with st.container(border=True):
                st.markdown("#### Detalle Tabular por Municipio y Región")
                if not df_zonas.empty:
                    st.dataframe(
                        df_zonas[["fuente", "pais", "estado", "municipio", "total_envios", "distancia_prom_km", "ratio_tiempo_dist_h_km", "pct_retraso"]],
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "total_envios": st.column_config.NumberColumn("Envíos", format="%d"),
                            "distancia_prom_km": st.column_config.NumberColumn("Dist. Prom.", format="%.1f km"),
                            "ratio_tiempo_dist_h_km": st.column_config.NumberColumn("Ratio (h/km)", format="%.3f"),
                            "pct_retraso": st.column_config.ProgressColumn("% Retraso", format="%.1f%%", min_value=0, max_value=100),
                        },
                    )
                else:
                    st.caption("Sin registros tabulares para los filtros actuales.")

        with sub2:
            with st.container(border=True):
                st.markdown("#### Demanda Logística por Día y Franja Horaria (P4)")
                st.pyplot(plot_matriz_horarios(df_horarios), use_container_width=True)

        with sub3:
            col_a, col_b = st.columns(2)
            with col_a:
                with st.container(border=True):
                    st.markdown("#### Ciclo Interno vs. Tránsito (P6)")
                    st.pyplot(plot_preparacion_vs_transporte(df_tiempos), use_container_width=True)
            with col_b:
                with st.container(border=True):
                    st.markdown("#### Precisión de Tiempo Aproximado de Entrega (P5 y P7)")
                    st.pyplot(plot_eta_vs_real(df_tiempos), use_container_width=True)

    # --- PESTAÑA 2: DESPACHAR NUEVO ENVÍO (CON ORIGEN Y DISTANCIA PARA SUPABASE) ---
    with tab_despacho:
        with st.container(border=True):
            st.markdown("#### Asignación y Despacho de Envío en Tiempo Real")
            disp = [v for v in flota if str(v.get("estadooperativo", "")).upper() == "DISPONIBLE"]
            clientes = listar_clientes()

            if not disp:
                st.warning("No hay unidades en estado DISPONIBLE. Registra una unidad o actualiza su estado en la pestaña 'Flota'.")
            elif not clientes:
                st.warning("No hay clientes registrados en Supabase. Crea uno en la pestaña 'Gestión de Clientes'.")
            else:
                col_f1, col_f2 = st.columns(2)
                opciones_cli = {
                    f"{c['id_usuario']} — {c['nombre']} ({c.get('nombre_municipio')}, {c.get('nombre_estado')})": c
                    for c in clientes
                }
                opciones_veh = {
                    f"#{v['id_vehiculo']} [{v['placa']}] — {v['tipo_vehiculo']} ({v['modelo']})": v
                    for v in disp
                }

                cli_sel_label = col_f1.selectbox("Cliente Destinatario", list(opciones_cli.keys()), key="despacho_cli_sel")
                veh_sel_label = col_f2.selectbox("Unidad / Vehículo Disponible", list(opciones_veh.keys()), key="despacho_veh_sel")
                cli_obj = opciones_cli[cli_sel_label]
                veh_obj = opciones_veh[veh_sel_label]

                st.markdown("**Punto de Origen del Despacho**")
                p_orig, e_orig, m_orig = _selector_ubicacion_supabase(
                    "despacho_orig", pais_default=cli_obj.get("nombre_pais") or "VENEZUELA"
                )

                p_dest = cli_obj.get("nombre_pais") or "VENEZUELA"
                e_dest = cli_obj.get("nombre_estado") or ""
                m_dest = cli_obj.get("nombre_municipio") or ""

                la1, lo1 = obtener_coordenadas(m_orig, e_orig, p_orig)
                la2, lo2 = obtener_coordenadas(m_dest, e_dest, p_dest)
                dist_sugerida = calcular_distancia_haversine(la1, lo1, la2, lo2)
                if dist_sugerida <= 0:
                    dist_sugerida = 10.0

                clave_ruta = f"dist_km_{cli_obj['id_usuario']}_{p_orig}_{e_orig}_{m_orig}"
                distancia_km = st.number_input(
                    "Distancia estimada de ruta (km)",
                    min_value=0.1,
                    value=float(round(dist_sugerida, 2)),
                    step=0.5,
                    key=clave_ruta,
                )

                eta_prev = estimar_eta_ruta(
                    veh_obj["id_vehiculo"], p_orig, e_orig, m_orig, p_dest, e_dest, m_dest
                )
                tipo_veh_sel = str(veh_obj.get("tipo_vehiculo") or "VEHÍCULO").strip().upper()

                st.info(
                    f"**Resumen:** {m_orig}, {e_orig} ({p_orig}) → **{m_dest}, {e_dest} ({p_dest})** "
                    f"({cli_obj.get('direccion', '')}) • **Tipo de vehículo:** {tipo_veh_sel} • "
                    f"**Distancia:** {distancia_km:.1f} km • **Tiempo aproximado en {tipo_veh_sel}:** {formatear_dhms(eta_prev)}"
                )

                if st.button("🚀 Despachar Envío Ahora", type="primary"):
                    ok, msg = despachar_envio(
                        id_cliente=cli_obj["id_usuario"],
                        id_vehiculo=veh_obj["id_vehiculo"],
                        pais_orig=p_orig,
                        edo_orig=e_orig,
                        muni_orig=m_orig,
                        pais_dest=p_dest,
                        edo_dest=e_dest,
                        muni_dest=m_dest,
                        distancia_km=distancia_km,
                    )
                    if ok:
                        limpiar_cache_analitica()
                        st.success(msg)
                        time.sleep(0.8)
                        st.rerun()
                    else:
                        st.error(msg)

    # --- PESTAÑA 3: FLOTA EN TIEMPO REAL, EDICIÓN DE ESTADOS Y ALTA DE UNIDADES ---
    with tab_flota:
        with st.container(border=True):
            c_t, c_b1, c_b2 = st.columns([2, 1.15, 1.15])
            with c_t:
                st.markdown("#### Monitor y Edición de Unidades Activas (Supabase)")
                st.caption("Haz clic sobre cualquier celda en **Estado Operativo** para modificar el estado y guarda los cambios.")

            if c_b1.button("🛬 Recibir Retornando en Base", use_container_width=True):
                cant, msg = confirmar_retorno_base()
                if cant > 0:
                    limpiar_cache_analitica()
                    st.success(msg)
                    time.sleep(0.7)
                    st.rerun()
                else:
                    st.info(msg)

            if c_b2.button("🚨 Verificar Extravíos", use_container_width=True):
                alertas = verificar_extraviados(UMBRAL_EXTRAVIO_MIN)
                if alertas:
                    limpiar_cache_analitica()
                    for a in alertas:
                        st.error(a)
                    time.sleep(1.2)
                    st.rerun()
                else:
                    st.success(f"Toda la flota opera dentro del límite seguro ({UMBRAL_EXTRAVIO_MIN:.0f} min).")

            envios_activos = obtener_envios(estado_envio="EN CAMINO")
            mapa_env_por_veh = {e["id_vehiculo"]: e for e in envios_activos}

            if not flota:
                st.info("Aún no hay vehículos registrados en la tabla `vehiculos` de Supabase.")
            else:
                filas_flota = []
                for v in flota:
                    env_act = mapa_env_por_veh.get(v["id_vehiculo"])
                    t_ruta = "N/A"
                    env_id_str = "Ninguno"
                    if env_act:
                        env_id_str = f"ENV-{env_act['id_envio']}"
                        trans = calcular_minutos_transcurridos(env_act.get("tiempo_salida"))
                        if trans is not None:
                            t_ruta = f"{trans:.1f} min"

                    est_actual = str(v.get("estadooperativo", "DISPONIBLE")).upper()
                    filas_flota.append({
                        "ID": int(v["id_vehiculo"]),
                        "Placa": v["placa"],
                        "Tipo": v["tipo_vehiculo"],
                        "Modelo": v["modelo"],
                        "Estado Operativo": est_actual,
                        "Envío Activo": env_id_str,
                        "Tiempo en Ruta": t_ruta,
                    })

                df_flota = pd.DataFrame(filas_flota).reset_index(drop=True)
                df_flota_editado = st.data_editor(
                    df_flota,
                    use_container_width=True,
                    hide_index=True,
                    key="editor_flota_unidades",
                    disabled=["ID", "Placa", "Tipo", "Modelo", "Envío Activo", "Tiempo en Ruta"],
                    column_config={
                        "Estado Operativo": st.column_config.SelectboxColumn(
                            "Estado Operativo (Editable)",
                            options=ESTADOS_VEHICULO,
                            required=True,
                        )
                    },
                )

                cambios = df_flota["Estado Operativo"] != df_flota_editado["Estado Operativo"]
                if st.button("💾 Guardar Cambios de Estado", type="primary", disabled=not cambios.any()):
                    actualizados = 0
                    for idx in df_flota_editado[cambios].index:
                        uid = int(df_flota_editado.loc[idx, "ID"])
                        nuevo_est = df_flota_editado.loc[idx, "Estado Operativo"]
                        ok, msg = actualizar_estado_vehiculo(uid, nuevo_est)
                        if ok:
                            actualizados += 1
                        else:
                            st.error(msg)
                    if actualizados > 0:
                        limpiar_cache_analitica()
                        st.success(f"Se actualizaron {actualizados} unidad(es) en Supabase.")
                        time.sleep(0.7)
                        st.rerun()

        with st.container(border=True):
            st.markdown("#### ➕ Agregar Nueva Unidad a la Flota")
            st.caption("El ID numérico lo asigna automáticamente PostgreSQL/Supabase al guardar.")
            with st.form("form_agregar_unidad", clear_on_submit=True):
                u1, u2, u3, u4 = st.columns([1.2, 1.0, 1.6, 1.1])
                nueva_placa = u1.text_input("Placa / Matrícula", placeholder="DRN-500E")
                nuevo_tipo = u2.selectbox("Tipo de Vehículo", TIPOS_VEHICULO)
                nuevo_modelo = u3.text_input("Modelo", placeholder="Ej. DJI Matrice 30T")
                nuevo_estado_ini = u4.selectbox("Estado Inicial", ["DISPONIBLE", "MANTENIMIENTO"])

                if st.form_submit_button("Registrar Nueva Unidad", type="primary"):
                    ok, msg = agregar_vehiculo(nueva_placa, nuevo_tipo, nuevo_modelo, nuevo_estado_ini)
                    if ok:
                        limpiar_cache_analitica()
                        st.success(msg)
                        time.sleep(0.7)
                        st.rerun()
                    else:
                        st.error(msg)

    # --- PESTAÑA 4: GESTIÓN DE CLIENTES (SUPABASE) ---
    with tab_clientes:
        col_cli_form, col_cli_lista = st.columns([1.15, 1.35])

        with col_cli_form:
            with st.container(border=True):
                st.markdown("#### ➕ Añadir Nuevo Cliente")
                st.caption("Se guarda directamente en la tabla `usuarios` de Supabase validando la ubicación.")

                c_id, c_nom = st.columns(2)
                cli_new_id = c_id.text_input("ID de Cliente", placeholder="CLI-003", key="admin_cli_id")
                cli_new_nom = c_nom.text_input("Nombre Completo / Empresa", placeholder="Ej. Ana Martínez", key="admin_cli_nom")
                cli_new_pass = st.text_input("Contraseña de Acceso", value="1234", type="password", key="admin_cli_pass")

                cli_pais, cli_edo, cli_muni = _selector_ubicacion_supabase("admin_cli")
                cli_dir = st.text_input("Dirección Exacta", placeholder="Av. Libertador, Torre B, Piso 3", key="admin_cli_dir")

                if st.button("Registrar Cliente", type="primary", use_container_width=True):
                    ok, msg = registrar_cliente(cli_new_id, cli_new_nom, cli_new_pass, cli_pais, cli_edo, cli_muni, cli_dir)
                    if ok:
                        limpiar_cache_analitica()
                        st.success(msg)
                        time.sleep(0.7)
                        st.rerun()
                    else:
                        st.error(msg)

        with col_cli_lista:
            with st.container(border=True):
                st.markdown("#### 📋 Directorio de Clientes Registrados (Supabase)")
                lista_clientes = listar_clientes()
                if not lista_clientes:
                    st.info("No hay clientes registrados en Supabase todavía.")
                else:
                    df_clientes = pd.DataFrame(lista_clientes).rename(
                        columns={
                            "id_usuario": "ID",
                            "nombre": "Nombre",
                            "nombre_pais": "País",
                            "nombre_estado": "Estado",
                            "nombre_municipio": "Municipio",
                            "direccion": "Dirección Exacta",
                        }
                    )
                    st.dataframe(df_clientes, use_container_width=True, hide_index=True)

    # --- PESTAÑA 5: HISTORIAL Y TIEMPOS PROMEDIO (SUPABASE) ---
    with tab_hist:
        with st.container(border=True):
            st.markdown("#### Bitácora de Envíos SkyTrack (Supabase)")
            todos_env = obtener_envios()
            if todos_env:
                cols_mostrar = [
                    "id_envio",
                    "id_cliente",
                    "id_vehiculo",
                    "estado_origen",
                    "estado_destino",
                    "municipio_destino",
                    "distancia",
                    "estado_envio",
                    "eta_estimado_min",
                    "duracion_real_min",
                ]
                df_env = pd.DataFrame(todos_env)
                cols_ok = [c for c in cols_mostrar if c in df_env.columns]
                st.dataframe(df_env[cols_ok], use_container_width=True, hide_index=True)
            else:
                st.info("No hay envíos registrados en Supabase.")

        df_edos, df_munis = obtener_promedios_eta_historicos()
        col_h1, col_h2 = st.columns(2)
        with col_h1:
            with st.container(border=True):
                st.markdown("#### Tiempos Promedio por Estado (Entregados)")
                if not df_edos.empty:
                    st.dataframe(df_edos, use_container_width=True, hide_index=True)
                else:
                    st.caption("Sin entregas finalizadas aún.")

        with col_h2:
            with st.container(border=True):
                st.markdown("#### Tiempos Promedio por Municipio (Entregados)")
                if not df_munis.empty:
                    st.dataframe(df_munis, use_container_width=True, hide_index=True)
                else:
                    st.caption("Sin entregas finalizadas aún.")


# ==============================================================================
# CONTROLADOR PRINCIPAL
# ==============================================================================
usuario_actual = st.session_state.get("usuario_actual")

if not usuario_actual:
    render_login_registro()
else:
    fuente_sel = "Todas"
    pais_sel = "Todos"

    with st.sidebar:
        st.markdown(f"### 👤 {usuario_actual['nombre']}")
        st.caption(f"Rol: **{usuario_actual['rol']}** • ID: `{usuario_actual['id']}`")
        if st.button("🚪 Cerrar Sesión", use_container_width=True):
            del st.session_state["usuario_actual"]
            st.rerun()

        st.divider()
        if usuario_actual["rol"] == "Operador":
            st.markdown("### Filtros Analíticos")
            if st.button("🔄 Actualizar Datos", use_container_width=True, key="btn_refrescar_operador"):
                limpiar_cache_analitica()
                st.rerun()

            df_z_ref = get_metricas_zonas()
            fuentes_disp = ["Todas"] + (sorted(df_z_ref["fuente"].unique().tolist()) if not df_z_ref.empty else [])
            paises_disp = ["Todos"] + (sorted(df_z_ref["pais"].unique().tolist()) if not df_z_ref.empty else [])

            fuente_sel = st.selectbox("Fuente de datos", fuentes_disp)
            pais_sel = st.selectbox("País de destino", paises_disp)

            st.divider()
            resumen = get_resumen_fuentes()
            st.markdown("**Fuentes cargadas**")
            if resumen:
                for f_nom, cant in resumen.items():
                    st.caption(f"• **{f_nom}:** {cant:,} envíos limpios")
            else:
                st.caption("Sin datos analíticos cargados todavía.")

        elif usuario_actual["rol"] == "Cliente":
            st.markdown("### Panel de Cliente")
            if st.button("🔄 Actualizar Datos", use_container_width=True, key="btn_refrescar_cliente"):
                limpiar_cache_analitica()
                st.rerun()

            st.divider()
            st.markdown("**Ubicación de Entrega**")
            st.caption(f"{usuario_actual['municipio']}, {usuario_actual['estado']} ({usuario_actual['pais']})")
            st.caption(usuario_actual["direccion"])

    # Contenido de la página principal (fuera de with st.sidebar)
    if usuario_actual["rol"] == "Cliente":
        render_panel_cliente(usuario_actual)
    else:
        render_panel_operador(usuario_actual, fuente_sel, pais_sel)