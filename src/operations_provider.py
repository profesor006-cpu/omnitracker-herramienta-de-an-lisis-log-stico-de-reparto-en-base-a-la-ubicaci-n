import os
from datetime import datetime
import pandas as pd
import streamlit as st

from database.databaseOT import (
    get_client,
    norm,
    minutos_a_dhms,
    listar_paises,
    listar_estados,
    listar_municipios,
    crear_usuario,
    iniciar_sesion,
    crear_vehiculo,
    listar_vehiculos,
    actualizar_estado_vehiculo as db_actualizar_estado_vehiculo,
    calcular_eta_politica,
    crear_envio,
    listar_envios,
    actualizar_estado_envio,
)
def formatear_dhms(minutos) -> str:
    """Convierte minutos al formato '0d 00h 00m 00s' usando minutos_a_dhms."""
    desglose = minutos_a_dhms(minutos)
    return desglose["texto"] if desglose else "N/A"

TOKEN_OPERADOR = os.getenv("TOKEN_OPERADOR", "SKYTRACK2026")
UMBRAL_EXTRAVIO_MIN = 10080.0

ESTADOS_VEHICULO = ["DISPONIBLE", "EN CAMINO", "RETORNANDO", "MANTENIMIENTO", "EXTRAVIADO"]
TIPOS_VEHICULO = ["DRON", "MOTO", "FURGONETA", "CAMION", "AVION", "CARRO", "BARCO"]


def _ahora_compatible(dt_ref: datetime) -> datetime:
    """Devuelve datetime.now() alineado con la zona horaria de dt_ref."""
    if dt_ref.tzinfo is not None:
        return datetime.now(dt_ref.tzinfo)
    return datetime.now()


def calcular_minutos_transcurridos(tiempo_salida_raw) -> float | None:
    if not tiempo_salida_raw:
        return None
    try:
        salida_dt = datetime.fromisoformat(str(tiempo_salida_raw).replace("Z", "+00:00"))
        ahora = _ahora_compatible(salida_dt)
        return max(0.0, (ahora - salida_dt).total_seconds() / 60.0)
    except Exception:
        return None


# ==============================================================================
# CATÁLOGO GEOGRÁFICO (CACHEADO DESDE SUPABASE)
# ==============================================================================
@st.cache_data(ttl=600, show_spinner=False)
def obtener_paises() -> list[str]:
    try:
        return listar_paises()
    except Exception:
        return []


@st.cache_data(ttl=600, show_spinner=False)
def obtener_estados(pais: str) -> list[str]:
    if not pais:
        return []
    try:
        return listar_estados(pais)
    except Exception:
        return []


@st.cache_data(ttl=600, show_spinner=False)
def obtener_municipios(pais: str, estado: str) -> list[str]:
    if not pais or not estado:
        return []
    try:
        return listar_municipios(pais, estado)
    except Exception:
        return []


# ==============================================================================
# AUTENTICACIÓN Y USUARIOS (SUPABASE)
# ==============================================================================
def autenticar_usuario(rol: str, user_id: str, contrasena: str, token: str = "") -> tuple[bool, str, dict | None]:
    rol_norm = norm(rol)
    if rol_norm == "OPERADOR" and token.strip() != TOKEN_OPERADOR:
        return False, "Acceso denegado: Token de seguridad empresarial incorrecto.", None

    try:
        usuario = iniciar_sesion(user_id, contrasena)
    except Exception as e:
        return False, f"Error de conexión con Supabase: {e}", None

    if not usuario:
        return False, "ID de usuario o contraseña incorrectos.", None

    if norm(usuario.get("rol")) != rol_norm:
        return False, f"Esta cuenta tiene rol '{usuario.get('rol')}', no '{rol_norm}'.", None

    perfil = {
        "id": usuario["id_usuario"],
        "nombre": usuario["nombre"],
        "rol": "Operador" if rol_norm == "OPERADOR" else "Cliente",
        "pais": usuario.get("nombre_pais") or "VENEZUELA",
        "estado": usuario.get("nombre_estado") or "",
        "municipio": usuario.get("nombre_municipio") or "",
        "direccion": usuario.get("direccion") or "",
    }
    return True, f"Bienvenido/a, {perfil['nombre']}", perfil


def registrar_cliente(
    user_id: str,
    nombre: str,
    contrasena: str,
    pais: str,
    estado: str,
    municipio: str,
    direccion: str,
) -> tuple[bool, str]:
    if not user_id.strip() or not nombre.strip() or not contrasena or not direccion.strip():
        return False, "Completa todos los campos obligatorios."
    try:
        creado = crear_usuario(
            id_usuario=user_id,
            nombre=nombre,
            password=contrasena,
            rol="CLIENTE",
            pais=pais,
            estado=estado,
            municipio=municipio,
            direccion=direccion,
        )
        return True, f"Cliente '{creado['nombre']}' ({creado['id_usuario']}) registrado en Supabase."
    except Exception as e:
        return False, f"No se pudo registrar el cliente: {e}"


def registrar_operador(user_id: str, nombre: str, contrasena: str, token: str) -> tuple[bool, str]:
    if token.strip() != TOKEN_OPERADOR:
        return False, "Token de Seguridad Empresarial inválido."
    if not user_id.strip() or not nombre.strip() or not contrasena:
        return False, "Completa todos los campos obligatorios."
    try:
        creado = crear_usuario(
            id_usuario=user_id,
            nombre=nombre,
            password=contrasena,
            rol="OPERADOR",
        )
        return True, f"Operador '{creado['nombre']}' ({creado['id_usuario']}) registrado en Supabase."
    except Exception as e:
        return False, f"No se pudo registrar el operador: {e}"


def listar_clientes() -> list[dict]:
    try:
        client = get_client()
        resp = (
            client.table("usuarios")
            .select("id_usuario, nombre, nombre_pais, nombre_estado, nombre_municipio, direccion")
            .eq("rol", "CLIENTE")
            .order("id_usuario")
            .execute()
        )
        return resp.data or []
    except Exception:
        return []


# ==============================================================================
# FLOTA DE VEHÍCULOS (SUPABASE)
# ==============================================================================
def obtener_flota() -> list[dict]:
    try:
        return listar_vehiculos()
    except Exception:
        return []


def agregar_vehiculo(placa: str, tipo_vehiculo: str, modelo: str, estado_operativo: str = "DISPONIBLE") -> tuple[bool, str]:
    if not placa.strip() or not modelo.strip():
        return False, "Completa la placa/matrícula y el modelo de la unidad."
    try:
        nuevo = crear_vehiculo(
            placa=placa,
            tipo_vehiculo=tipo_vehiculo,
            modelo=modelo,
            estado_operativo=estado_operativo,
        )
        return True, f"Unidad #{nuevo['id_vehiculo']} [{nuevo['placa']}] ({nuevo['tipo_vehiculo']}) registrada en Supabase."
    except Exception as e:
        return False, f"No se pudo registrar la unidad: {e}"


def actualizar_estado_vehiculo(id_vehiculo: int, nuevo_estado: str) -> tuple[bool, str]:
    try:
        db_actualizar_estado_vehiculo(int(id_vehiculo), nuevo_estado)
        return True, f"Estado de unidad #{id_vehiculo} actualizado a {norm(nuevo_estado)}."
    except Exception as e:
        return False, f"Error actualizando unidad #{id_vehiculo}: {e}"


# ==============================================================================
# ENVÍOS, ETA Y CONTROL OPERATIVO (SUPABASE)
# ==============================================================================
def obtener_envios(id_cliente: str | None = None, estado_envio: str | None = None) -> list[dict]:
    try:
        return listar_envios(estado_envio=estado_envio, id_cliente=id_cliente)
    except Exception:
        return []


def estimar_eta_ruta(
    id_vehiculo: int | None,
    pais_orig: str,
    edo_orig: str,
    muni_orig: str,
    pais_dest: str,
    edo_dest: str,
    muni_dest: str,
) -> float:
    try:
        veh_id = id_vehiculo
        if veh_id is None:
            flota = obtener_flota()
            if not flota:
                return 120.0
            veh_id = flota[0]["id_vehiculo"]

        return calcular_eta_politica(
            id_vehiculo=int(veh_id),
            pais_origen=pais_orig,
            estado_origen=edo_orig,
            municipio_origen=muni_orig,
            pais_destino=pais_dest,
            estado_destino=edo_dest,
            municipio_destino=muni_dest,
        )
    except Exception:
        return 120.0


def despachar_envio(
    id_cliente: str,
    id_vehiculo: int,
    pais_orig: str,
    edo_orig: str,
    muni_orig: str,
    pais_dest: str,
    edo_dest: str,
    muni_dest: str,
    distancia_km: float,
) -> tuple[bool, str]:
    try:
        nuevo = crear_envio(
            id_cliente=id_cliente,
            id_vehiculo=int(id_vehiculo),
            pais_origen=pais_orig,
            estado_origen=edo_orig,
            municipio_origen=muni_orig,
            pais_destino=pais_dest,
            estado_destino=edo_dest,
            municipio_destino=muni_dest,
            distancia=float(distancia_km),
            eta_estimado_min=0,
            tiempo_salida=datetime.now().isoformat(),
            tiempo_entrega=None,
            estado_envio="EN CAMINO",
        )
        db_actualizar_estado_vehiculo(int(id_vehiculo), "EN CAMINO")
        return (
            True,
            f"Envío #{nuevo['id_envio']} despachado en Supabase (Unidad #{id_vehiculo}). "
            f"ETA asignado: {nuevo.get('eta_estimado_min')} min.",
        )
    except Exception as e:
        return False, f"Error al despachar envío: {e}"


def confirmar_recepcion_cliente(id_envio: int) -> tuple[bool, str]:
    try:
        actualizado = actualizar_estado_envio(int(id_envio), "ENTREGADO")
        id_veh = actualizado.get("id_vehiculo")
        if id_veh is not None:
            db_actualizar_estado_vehiculo(int(id_veh), "RETORNANDO")
        dur = actualizado.get("duracion_real_min")
        return (
            True,
            f"Envío #{id_envio} marcado como ENTREGADO ({dur} min). "
            f"La unidad #{id_veh} cambió a estado RETORNANDO.",
        )
    except Exception as e:
        return False, f"No se pudo confirmar la recepción: {e}"


def confirmar_retorno_base() -> tuple[int, str]:
    try:
        retornando = listar_vehiculos(estado_operativo="RETORNANDO")
        if not retornando:
            return 0, "No hay unidades en estado RETORNANDO en este momento."
        for v in retornando:
            db_actualizar_estado_vehiculo(int(v["id_vehiculo"]), "DISPONIBLE")
        return len(retornando), f"{len(retornando)} unidad(es) recibida(s) en base y marcadas como DISPONIBLE."
    except Exception as e:
        return 0, f"Error al confirmar retorno: {e}"


def verificar_extraviados(umbral_min: float = UMBRAL_EXTRAVIO_MIN) -> list[str]:
    alertas = []
    try:
        en_camino = listar_envios(estado_envio="EN CAMINO")
        for env in en_camino:
            min_trans = calcular_minutos_transcurridos(env.get("tiempo_salida"))
            if min_trans is not None and min_trans > umbral_min:
                actualizar_estado_envio(int(env["id_envio"]), "EXTRAVIADO")
                if env.get("id_vehiculo") is not None:
                    db_actualizar_estado_vehiculo(int(env["id_vehiculo"]), "EXTRAVIADO")
                alertas.append(
                    f"Envío #{env['id_envio']} (Unidad #{env['id_vehiculo']}) marcado como EXTRAVIADO "
                    f"({min_trans:.1f} min > {umbral_min:.0f} min)."
                )
    except Exception as e:
        alertas.append(f"Error al verificar extravíos: {e}")
    return alertas


def obtener_promedios_eta_historicos() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calcula promedios históricos reales por Estado y Municipio desde envíos ENTREGADOS."""
    entregados = obtener_envios(estado_envio="ENTREGADO")
    if not entregados:
        return pd.DataFrame(), pd.DataFrame()

    df = pd.DataFrame(entregados)
    df["duracion_real_min"] = pd.to_numeric(df["duracion_real_min"], errors="coerce")
    df = df.dropna(subset=["duracion_real_min"])
    if df.empty:
        return pd.DataFrame(), pd.DataFrame()

    df_edos = (
        df.groupby("estado_destino", as_index=False)
        .agg(
            Promedio_min=("duracion_real_min", "mean"),
            Entregas=("id_envio", "count"),
        )
        .rename(columns={"estado_destino": "Estado", "Promedio_min": "Promedio (min)"})
    )
    df_edos["Promedio (min)"] = df_edos["Promedio (min)"].round(2)

    df_munis = (
        df.groupby(["municipio_destino", "estado_destino"], as_index=False)
        .agg(
            Promedio_min=("duracion_real_min", "mean"),
            Entregas=("id_envio", "count"),
        )
        .rename(
            columns={
                "municipio_destino": "Municipio",
                "estado_destino": "Estado",
                "Promedio_min": "Promedio (min)",
            }
        )
    )
    df_munis["Promedio (min)"] = df_munis["Promedio (min)"].round(2)
    return df_edos, df_munis