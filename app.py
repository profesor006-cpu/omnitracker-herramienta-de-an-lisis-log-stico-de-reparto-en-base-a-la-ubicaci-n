import time
import pandas as pd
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
from src.operations_provider import (
    UBICACIONES_CATALOGO,
    ESTADOS_VEHICULO,
    TIPOS_VEHICULO,
    cargar_bd,
    autenticar_usuario,
    registrar_cliente,
    registrar_operador,
    agregar_vehiculo,
    actualizar_estado_vehiculo,
    obtener_eta_cascada,
    despachar_envio,
    confirmar_retorno_base,
    verificar_extraviados,
    confirmar_recepcion_cliente,
)

st.set_page_config(
    page_title="Omnitracker | Grupo Sharkode",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Estilos CSS Dark Slate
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
            font-size: 1.55rem;
            color: #F8FAFC;
            font-weight: 700;
        }
        [data-testid="stVerticalBlockBorderWrapper"] > div {
            background-color: #1E293B;
            border-color: #334155 !important;
            border-radius: 12px;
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


# ==============================================================================
# VISTA 1: PANTALLA DE ACCESO Y REGISTRO (CUANDO NO HAY SESIÓN ACTIVA)
# ==============================================================================
def render_login_registro():
    render_banner("Control operativo en tiempo real (SkyTrack) y analítica logística comparada (Olist & DataCo)")

    _, col_centro, _ = st.columns([1, 1.6, 1])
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

                    submitted = st.form_submit_button("Ingresar al Sistema", type="primary", use_container_width=True)
                    if submitted:
                        ok, msg, usuario = autenticar_usuario(rol_login, user_id, contrasena, token)
                        if ok:
                            st.session_state["usuario_actual"] = usuario
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

                st.info(
                    "**Credenciales de prueba rápida:**\n"
                    "- **Cliente:** ID `CLI-001` | Clave `1234`\n"
                    "- **Operador (Admin):** ID `OPE-001` | Clave `1234` | Token `SKYTRACK2026`"
                )

            with tab_reg:
                rol_reg = st.radio("Cuenta a registrar:", ["Cliente", "Operador"], horizontal=True, key="rol_reg")
                if rol_reg == "Cliente":
                    c1, c2 = st.columns(2)
                    new_id = c1.text_input("Nuevo ID de Cliente", placeholder="CLI-003", key="reg_cli_id")
                    new_nombre = c2.text_input("Nombre Completo", placeholder="Ej. Luis Ramírez", key="reg_cli_nom")
                    new_pass = st.text_input("Contraseña", type="password", key="reg_cli_pass")

                    c3, c4 = st.columns(2)
                    estado_sel = c3.selectbox("Estado", list(UBICACIONES_CATALOGO.keys()), key="reg_cli_edo")
                    muni_sel = c4.selectbox("Municipio", UBICACIONES_CATALOGO[estado_sel], key="reg_cli_muni")
                    direccion = st.text_input("Dirección Exacta", placeholder="Av. Principal, Edif. Sol, Piso 2", key="reg_cli_dir")

                    if st.button("Crear Cuenta de Cliente", type="primary", use_container_width=True):
                        ok, msg = registrar_cliente(new_id, new_nombre, new_pass, estado_sel, muni_sel, direccion)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)
                else:
                    with st.form("form_reg_operador"):
                        token_op = st.text_input("Token de Seguridad Empresarial", type="password", placeholder="SKYTRACK2026")
                        c1, c2 = st.columns(2)
                        new_op_id = c1.text_input("Nuevo ID de Operador", placeholder="OPE-002")
                        new_op_nom = c2.text_input("Nombre del Operador")
                        new_op_pass = st.text_input("Contraseña", type="password")

                        if st.form_submit_button("Crear Cuenta de Operador", type="primary", use_container_width=True):
                            ok, msg = registrar_operador(new_op_id, new_op_nom, new_op_pass, token_op)
                            if ok:
                                st.success(msg)
                            else:
                                st.error(msg)


# ==============================================================================
# VISTA 2: PANEL DEL CLIENTE (MIS ENVÍOS, RECIBIR PAQUETE, CONSULTAR ETA)
# ==============================================================================
def render_panel_cliente(cliente: dict):
    render_banner(
        f"Bienvenido/a, {cliente['nombre']} • Zona registrada: {cliente['municipio']}, {cliente['estado']}",
        badge=f"PORTAL CLIENTE • {cliente['id']}",
    )

    bd = cargar_bd()
    mis_envios = [e for e in bd.get("envios", []) if e["cliente_id"].upper() == cliente["id"].upper()]
    en_camino = [e for e in mis_envios if e["estado_envio"] == "En Camino"]
    entregados = [e for e in mis_envios if e["estado_envio"] == "Entregado"]
    eta_actual, criterio_eta = obtener_eta_cascada(cliente["estado"], cliente["municipio"])

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Mis Envíos Totales", len(mis_envios))
    k2.metric("Paquetes en Camino", len(en_camino))
    k3.metric("Paquetes Entregados", len(entregados))
    k4.metric("ETA Estimado a tu Zona", f"{eta_actual:.0f} min")

    st.write("")
    tab1, tab2, tab3 = st.tabs([
        "📦 Estado de Mis Envíos",
        "📬 Confirmar 'Recibí mi Paquete'",
        "⏱️ Estimación Inteligente (ETA)",
    ])

    with tab1:
        with st.container(border=True):
            st.markdown("#### Historial y Seguimiento en Tiempo Real")
            if not mis_envios:
                st.info("Aún no tienes envíos registrados a tu nombre.")
            else:
                filas = []
                ahora = time.time()
                for e in mis_envios:
                    est = e["estado_envio"]
                    if est == "Entregado":
                        detalle_tiempo = f"Entregado en {e.get('tiempo_real_minutos', 0):.1f} min"
                    elif est == "En Camino" and e.get("timestamp_salida"):
                        transcurrido = (ahora - e["timestamp_salida"]) / 60
                        restante = max(0.0, (e.get("eta_minutos") or 45) - transcurrido)
                        detalle_tiempo = f"En ruta: {transcurrido:.1f} min (Faltan ~{restante:.1f} min)"
                    else:
                        detalle_tiempo = est

                    filas.append({
                        "ID Envío": e["id"],
                        "Unidad": e["vehiculo_id"],
                        "Destino": f"{e['municipio_destino']}, {e['estado_destino']}",
                        "Estado": est,
                        "ETA Prometido": f"{e.get('eta_minutos', 45):.1f} min",
                        "Tiempo Transcurrido / Real": detalle_tiempo,
                    })
                st.dataframe(pd.DataFrame(filas), use_container_width=True, hide_index=True)

    with tab2:
        with st.container(border=True):
            st.markdown("#### Confirmar Recepción de Envío Activo")
            st.caption("Al confirmar la recepción, se calcula el tiempo real de entrega, se actualiza el promedio ETA de tu zona y la unidad inicia su retorno a base.")
            if not en_camino:
                st.info("No tienes ningún paquete 'En Camino' pendiente por confirmar en este momento.")
            else:
                opciones = {
                    f"{e['id']} — Unidad {e['vehiculo_id']} (En ruta hace {(time.time() - e['timestamp_salida'])/60:.1f} min)": e["id"]
                    for e in en_camino
                }
                seleccion = st.selectbox("Selecciona el paquete que acabas de recibir:", list(opciones.keys()))
                if st.button("✅ Confirmar 'Recibí mi Paquete'", type="primary"):
                    ok, msg = confirmar_recepcion_cliente(opciones[seleccion])
                    if ok:
                        st.success(msg)
                        time.sleep(0.8)
                        st.rerun()
                    else:
                        st.error(msg)

    with tab3:
        with st.container(border=True):
            st.markdown("#### Cálculo de Tiempo Estimado en Cascada")
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"**Estado:** {cliente['estado']}")
                st.markdown(f"**Municipio:** {cliente['municipio']}")
                st.markdown(f"**Dirección:** {cliente['direccion']}")
            with c2:
                st.metric("Tiempo Estimado de Entrega (ETA)", f"{eta_actual:.1f} minutos")
                st.caption(f"Criterio aplicado: **{criterio_eta}**")


# ==============================================================================
# VISTA 3: PANEL DE OPERADOR / ADMIN (BI OMNITRACKER + OPERACIONES SKYTRACK)
# ==============================================================================
def render_panel_operador(operador: dict, fuente_sel: str, pais_sel: str):
    render_banner(
        f"Operador activo: {operador['nombre']} • Control de flota, clientes, despachos y analítica comparada",
        badge=f"PANEL ADMINISTRADOR • {operador['id']}",
    )

    df_zonas = get_metricas_zonas()
    df_horarios = get_patrones_horarios()
    df_tiempos = get_tiempos_logisticos()

    if fuente_sel != "Todas":
        df_zonas = df_zonas[df_zonas["fuente"] == fuente_sel]
        df_horarios = df_horarios[df_horarios["fuente"] == fuente_sel]
        df_tiempos = df_tiempos[df_tiempos["fuente"] == fuente_sel]
    if pais_sel != "Todos":
        df_zonas = df_zonas[df_zonas["pais"] == pais_sel]

    bd = cargar_bd()
    unidades_disp = sum(1 for v in bd["vehiculos"] if v["estado"] == "Disponible")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Volumen Total Analizado", f"{int(df_zonas['total_envios'].sum()):,}")
    k2.metric("Zonas sin Cobertura (0)", f"{int((df_zonas['total_envios'] == 0).sum())} zonas")
    k3.metric("Ratio Tiempo / Distancia", f"{df_zonas['ratio_tiempo_dist_h_km'].mean():.3f} h/km")
    k4.metric("Unidades Disponibles (SkyTrack)", f"{unidades_disp} / {len(bd['vehiculos'])}")

    st.write("")
    tab_bi, tab_despacho, tab_flota, tab_clientes, tab_hist = st.tabs([
        "📊 Analítica y Mapas (7 Preguntas)",
        "📦 Despachar Envío",
        "🚁 Flota en Tiempo Real y Alertas",
        "👥 Gestión de Clientes",
        "🗂️ Historial y Promedios ETA",
    ])

    # --- PESTAÑA 1: DASHBOARD ANALÍTICO OMNITRACKER ---
    with tab_bi:
        sub1, sub2, sub3 = st.tabs([
            "📍 Cobertura y Mapas de Calor (P1, P2, P3, P5)",
            "🕒 Horarios y Días Pico (P4)",
            "⏱️ Preparación, Transporte y Desviación ETA (P5, P6, P7)",
        ])

        with sub1:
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
                st.plotly_chart(crear_mapa_retrasos_plotly(df_zonas), use_container_width=True)

            with st.container(border=True):
                st.markdown("#### Detalle Tabular por Municipio y Región")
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
                    st.markdown("#### Precisión de Promesa de Entrega (P5 y P7)")
                    st.pyplot(plot_eta_vs_real(df_tiempos), use_container_width=True)

    # --- PESTAÑA 2: DESPACHAR NUEVO ENVÍO ---
    with tab_despacho:
        with st.container(border=True):
            st.markdown("#### Asignación y Despacho de Envío en Tiempo Real")
            disp = [v for v in bd["vehiculos"] if v["estado"] == "Disponible"]
            clientes = bd["usuarios"]["clientes"]

            if not disp:
                st.warning("No hay unidades disponibles en este momento. Cambia el estado de una unidad o recibe las que están retornando en 'Flota en Tiempo Real'.")
            elif not clientes:
                st.warning("No hay clientes registrados en el sistema. Agrega uno en 'Gestión de Clientes'.")
            else:
                col_f1, col_f2 = st.columns(2)
                opciones_cli = {f"{c['id']} — {c['nombre']} ({c['municipio']}, {c['estado']})": c for c in clientes}
                opciones_veh = {f"{v['id']} [{v.get('placa', 'N/A')}] — {v['tipo']} ({v['modelo']})": v for v in disp}

                cli_sel_label = col_f1.selectbox("Cliente Destinatario", list(opciones_cli.keys()))
                veh_sel_label = col_f2.selectbox("Unidad / Vehículo Disponible", list(opciones_veh.keys()))

                cli_obj = opciones_cli[cli_sel_label]
                veh_obj = opciones_veh[veh_sel_label]
                eta_prev, crit_prev = obtener_eta_cascada(cli_obj["estado"], cli_obj["municipio"])

                st.info(
                    f"**Resumen de despacho:** Destino en **{cli_obj['direccion']}** ({cli_obj['municipio']}, {cli_obj['estado']}) • "
                    f"**ETA calculado:** {eta_prev:.1f} min (*{crit_prev}*)"
                )

                if st.button("🚀 Despachar Envío Ahora", type="primary"):
                    ok, msg = despachar_envio(operador["id"], cli_obj["id"], veh_obj["id"])
                    if ok:
                        st.success(msg)
                        time.sleep(0.8)
                        st.rerun()
                    else:
                        st.error(msg)

    # --- PESTAÑA 3: ESTADO DE FLOTA, EDICIÓN DE ESTADOS Y NUEVAS UNIDADES ---
    with tab_flota:
        with st.container(border=True):
            c_t, c_b1, c_b2 = st.columns([2, 1.15, 1.15])
            with c_t:
                st.markdown("#### Monitor y Edición de Unidades Activas")
                st.caption("Haz clic sobre cualquier celda en **Estado Operativo** para modificar el estado de la unidad.")

            if c_b1.button("🛬 Recibir Retornando en Base", use_container_width=True):
                cant, msg = confirmar_retorno_base()
                if cant > 0:
                    st.success(msg)
                    time.sleep(0.7)
                    st.rerun()
                else:
                    st.info(msg)

            if c_b2.button("🚨 Verificar Extravíos", use_container_width=True):
                alertas = verificar_extraviados()
                if alertas:
                    for a in alertas:
                        st.error(a)
                    time.sleep(1.2)
                    st.rerun()
                else:
                    umbral = bd.get("config", {}).get("umbral_extravio_minutos", 180)
                    st.success(f"Toda la flota opera dentro del límite seguro ({umbral} min).")

            envios_map = {e["id"]: e for e in bd.get("envios", [])}
            ahora = time.time()
            filas_flota = []
            for v in bd["vehiculos"]:
                t_ruta = "N/A"
                if v.get("envio_activo_id") and v["envio_activo_id"] in envios_map:
                    env_act = envios_map[v["envio_activo_id"]]
                    if env_act.get("timestamp_salida"):
                        t_ruta = f"{(ahora - env_act['timestamp_salida']) / 60:.1f} min"
                filas_flota.append({
                    "ID Unidad": v["id"],
                    "Placa": v.get("placa", "N/A"),
                    "Tipo": v["tipo"],
                    "Modelo": v["modelo"],
                    "Estado Operativo": v["estado"],
                    "Envío Activo": v.get("envio_activo_id") or "Ninguno",
                    "Tiempo en Ruta": t_ruta,
                })

            df_flota = pd.DataFrame(filas_flota).reset_index(drop=True)
            df_flota_editado = st.data_editor(
                df_flota,
                use_container_width=True,
                hide_index=True,
                key="editor_flota_unidades",
                disabled=["ID Unidad", "Placa", "Tipo", "Modelo", "Envío Activo", "Tiempo en Ruta"],
                column_config={
                    "Estado Operativo": st.column_config.SelectboxColumn(
                        "Estado Operativo (Editable)",
                        help="Selecciona el nuevo estado operativo de la unidad",
                        options=ESTADOS_VEHICULO,
                        required=True,
                    )
                },
            )

            cambios_detectados = df_flota["Estado Operativo"] != df_flota_editado["Estado Operativo"]
            if st.button("💾 Guardar Cambios de Estado", type="primary", disabled=not cambios_detectados.any()):
                actualizados = 0
                for idx in df_flota_editado[cambios_detectados].index:
                    uid = df_flota_editado.loc[idx, "ID Unidad"]
                    nuevo_est = df_flota_editado.loc[idx, "Estado Operativo"]
                    ok, _ = actualizar_estado_vehiculo(uid, nuevo_est)
                    if ok:
                        actualizados += 1
                st.success(f"Se actualizaron {actualizados} unidad(es) correctamente.")
                time.sleep(0.7)
                st.rerun()

        with st.container(border=True):
            st.markdown("#### ➕ Agregar Nueva Unidad a la Flota")
            st.caption("Registra drones o vehículos terrestres en la tabla de flota para asignarlos a futuros despachos.")
            with st.form("form_agregar_unidad", clear_on_submit=True):
                u1, u2, u3, u4, u5 = st.columns([1, 1.1, 1, 1.6, 1.1])
                sugerido_id = f"UNT-{len(bd['vehiculos']) + 1:02d}"
                nuevo_vid = u1.text_input("ID Unidad", value=sugerido_id, placeholder="UNT-05")
                nueva_placa = u2.text_input("Placa / Matrícula", placeholder="DRN-500E")
                nuevo_tipo = u3.selectbox("Tipo", TIPOS_VEHICULO)
                nuevo_modelo = u4.text_input("Modelo", placeholder="Ej. DJI Matrice 30T")
                nuevo_estado_ini = u5.selectbox("Estado Inicial", ["Disponible", "Mantenimiento"])

                if st.form_submit_button("Registrar Nueva Unidad", type="primary"):
                    ok, msg = agregar_vehiculo(nuevo_vid, nueva_placa, nuevo_tipo, nuevo_modelo, nuevo_estado_ini)
                    if ok:
                        st.success(msg)
                        time.sleep(0.7)
                        st.rerun()
                    else:
                        st.error(msg)

    # --- PESTAÑA 4: GESTIÓN DE CLIENTES (AGREGAR NUEVO CON UBICACIÓN + DIRECTORIO) ---
    with tab_clientes:
        col_cli_form, col_cli_lista = st.columns([1, 1.35])

        with col_cli_form:
            with st.container(border=True):
                st.markdown("#### ➕ Añadir Nuevo Cliente")
                st.caption("Registra un cliente junto con su ubicación geográfica para habilitar despachos.")

                sugerido_cli = f"CLI-{len(bd['usuarios']['clientes']) + 1:03d}"
                cli_new_id = st.text_input("ID de Cliente", value=sugerido_cli, placeholder="CLI-003", key="admin_cli_id")
                cli_new_nom = st.text_input("Nombre Completo / Empresa", placeholder="Ej. Ana Martínez", key="admin_cli_nom")
                cli_new_pass = st.text_input("Contraseña de Acceso", value="1234", type="password", key="admin_cli_pass")

                c_ub1, c_ub2 = st.columns(2)
                cli_edo = c_ub1.selectbox("Estado de Destino", list(UBICACIONES_CATALOGO.keys()), key="admin_cli_edo")
                cli_muni = c_ub2.selectbox("Municipio de Destino", UBICACIONES_CATALOGO[cli_edo], key="admin_cli_muni")
                cli_dir = st.text_input("Dirección Exacta", placeholder="Av. Libertador, Torre B, Piso 3", key="admin_cli_dir")

                if st.button("Registrar Cliente", type="primary", use_container_width=True):
                    ok, msg = registrar_cliente(cli_new_id, cli_new_nom, cli_new_pass, cli_edo, cli_muni, cli_dir)
                    if ok:
                        st.success(msg)
                        time.sleep(0.7)
                        st.rerun()
                    else:
                        st.error(msg)

        with col_cli_lista:
            with st.container(border=True):
                st.markdown("#### 📋 Directorio de Clientes Registrados")
                st.caption("Ubicaciones activas disponibles en el módulo de despacho.")
                lista_clientes = bd["usuarios"]["clientes"]
                if not lista_clientes:
                    st.info("No hay clientes registrados.")
                else:
                    df_clientes = pd.DataFrame([
                        {
                            "ID": c["id"],
                            "Nombre": c["nombre"],
                            "Estado": c["estado"],
                            "Municipio": c["municipio"],
                            "Dirección Exacta": c["direccion"],
                        }
                        for c in lista_clientes
                    ])
                    st.dataframe(df_clientes, use_container_width=True, hide_index=True)

    # --- PESTAÑA 5: HISTORIAL SKYTRACK Y PROMEDIOS ETA ---
    with tab_hist:
        with st.container(border=True):
            st.markdown("#### Bitácora de Envíos SkyTrack")
            if bd["envios"]:
                df_env = pd.DataFrame(bd["envios"])[
                    ["id", "cliente_id", "vehiculo_id", "estado_destino", "municipio_destino", "estado_envio", "eta_minutos", "tiempo_real_minutos"]
                ]
                st.dataframe(df_env, use_container_width=True, hide_index=True)

        col_h1, col_h2 = st.columns(2)
        with col_h1:
            with st.container(border=True):
                st.markdown("#### Promedios ETA por Estado")
                edos = bd.get("historial_eta", {}).get("estados", {})
                if edos:
                    df_edos = pd.DataFrame([
                        {"Estado": k, "Promedio (min)": v["promedio_minutos"], "Entregas": len(v["tiempos_minutos"])}
                        for k, v in edos.items()
                    ])
                    st.dataframe(df_edos, use_container_width=True, hide_index=True)
                else:
                    st.caption("Sin entregas finalizadas aún.")

        with col_h2:
            with st.container(border=True):
                st.markdown("#### Promedios ETA por Municipio")
                munis = bd.get("historial_eta", {}).get("municipios", {})
                if munis:
                    df_munis = pd.DataFrame([
                        {"Municipio": k, "Estado": v["estado"], "Promedio (min)": v["promedio_minutos"], "Entregas": len(v["tiempos_minutos"])}
                        for k, v in munis.items()
                    ])
                    st.dataframe(df_munis, use_container_width=True, hide_index=True)
                else:
                    st.caption("Sin entregas finalizadas aún.")


# ==============================================================================
# CONTROLADOR PRINCIPAL DE NAVEGACIÓN
# ==============================================================================
usuario_actual = st.session_state.get("usuario_actual")

if not usuario_actual:
    render_login_registro()
else:
    with st.sidebar:
        st.markdown(f"### 👤 {usuario_actual['nombre']}")
        st.caption(f"Rol: **{usuario_actual['rol']}** • ID: `{usuario_actual['id']}`")
        if st.button("🚪 Cerrar Sesión", use_container_width=True):
            del st.session_state["usuario_actual"]
            st.rerun()

        st.divider()
        if usuario_actual["rol"] == "Operador":
            st.markdown("### Filtros Analíticos")
            df_z_ref = get_metricas_zonas()
            fuente_sel = st.selectbox("Fuente de datos", ["Todas"] + sorted(df_z_ref["fuente"].unique().tolist()))
            pais_sel = st.selectbox("País de destino", ["Todos"] + sorted(df_z_ref["pais"].unique().tolist()))
        else:
            st.markdown("**Ubicación de Entrega**")
            st.caption(f"{usuario_actual['municipio']}, {usuario_actual['estado']}")
            st.caption(usuario_actual["direccion"])

    if usuario_actual["rol"] == "Cliente":
        render_panel_cliente(usuario_actual)
    else:
        render_panel_operador(usuario_actual, fuente_sel, pais_sel)