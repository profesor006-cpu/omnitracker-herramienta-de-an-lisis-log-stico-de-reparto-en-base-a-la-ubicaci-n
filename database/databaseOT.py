import hashlib
import hmac
import os
from datetime import datetime
from dotenv import load_dotenv
import pandas as pd
from supabase import Client, create_client

# Carga variables desde .env al entorno del proceso
load_dotenv()


def norm(valor):
    # Normaliza texto a mayúsculas y colapsa espacios extra
    if not valor:
        return ""
    return " ".join(valor.strip().upper().split())


def get_client():
    # Crea el cliente de Supabase usando las credenciales del entorno
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")

    if not url or not key:
        raise ValueError("Faltan SUPABASE_URL o SUPABASE_KEY en el archivo .env")

    return create_client(url, key)


# ---------------------------------------------------------------------------
# GEOGRAFÍA
# ---------------------------------------------------------------------------

def validar_ubicacion(pais, estado, municipio, client=None):
    # Verifica si la combinación país-estado-municipio existe en el catálogo
    sb = client or get_client()
    res = (
        sb.table("municipios")
        .select("nombre")
        .eq("nombre_pais", norm(pais))
        .eq("nombre_estado", norm(estado))
        .eq("nombre", norm(municipio))
        .limit(1)
        .execute()
    )
    return bool(res.data)


def listar_paises(client=None):
    # Devuelve los nombres de países ordenados alfabéticamente
    sb = client or get_client()
    res = sb.table("paises").select("nombre").order("nombre").execute()
    return [fila["nombre"] for fila in (res.data or [])]


def listar_estados(pais, client=None):
    # Devuelve los estados pertenecientes a un país
    sb = client or get_client()
    res = (
        sb.table("estados")
        .select("nombre")
        .eq("nombre_pais", norm(pais))
        .order("nombre")
        .execute()
    )
    return [fila["nombre"] for fila in (res.data or [])]


def listar_municipios(pais, estado, client=None):
    # Devuelve los municipios de un estado y país específicos
    sb = client or get_client()
    res = (
        sb.table("municipios")
        .select("nombre")
        .eq("nombre_pais", norm(pais))
        .eq("nombre_estado", norm(estado))
        .order("nombre")
        .execute()
    )
    return [fila["nombre"] for fila in (res.data or [])]


# ---------------------------------------------------------------------------
# USUARIOS Y CONTRASEÑAS
# ---------------------------------------------------------------------------

def hashear_password(password_plana):
    # Bytes aleatorios únicos para que cada clave genere un resultado distinto
    pista_aleatoria = os.urandom(16)
    clave_en_bytes = password_plana.encode("utf-8")
    # Huella calculada tras 100,000 rondas PBKDF2-HMAC-SHA256
    huella_generada = hashlib.pbkdf2_hmac(
        "sha256", clave_en_bytes, pista_aleatoria, 100_000
    )
    return f"{pista_aleatoria.hex()}${huella_generada.hex()}"


def verificar_password(password_plana, password_guardada):
    # Verifica si la clave ingresada coincide con el par "pista$huella" guardado
    if not password_guardada or "$" not in password_guardada:
        return False

    pista_guardada_hex, huella_guardada_hex = password_guardada.split("$", 1)
    pista_en_bytes = bytes.fromhex(pista_guardada_hex)
    # Recalcula la huella usando exactamente la misma pista guardada
    huella_nueva = hashlib.pbkdf2_hmac(
        "sha256", password_plana.encode("utf-8"), pista_en_bytes, 100_000
    )
    return hmac.compare_digest(huella_nueva.hex(), huella_guardada_hex)


def crear_usuario(
    id_usuario,
    nombre,
    password,
    rol,
    pais=None,
    estado=None,
    municipio=None,
    direccion=None,
    client=None,
):
    # Registra un usuario con su contraseña ya hasheada y valida ubicación si es CLIENTE
    sb = client or get_client()
    rol_norm = norm(rol)

    if rol_norm not in ("OPERADOR", "CLIENTE"):
        raise ValueError(f"Rol inválido: {rol}. Solo se permite OPERADOR o CLIENTE.")

    pais_norm = None
    estado_norm = None
    muni_norm = None
    dir_norm = None

    if rol_norm == "CLIENTE":
        pais_norm = norm(pais) or None
        estado_norm = norm(estado) or None
        muni_norm = norm(municipio) or None
        dir_norm = norm(direccion) or None

        if any(x is not None for x in (pais_norm, estado_norm, muni_norm)):
            if not (pais_norm and estado_norm and muni_norm):
                raise ValueError(
                    "Si envías ubicación, debes indicar país, estado y municipio completos."
                )
            if not validar_ubicacion(pais_norm, estado_norm, muni_norm, client=sb):
                raise ValueError(
                    f"Ubicación no válida en catálogo: {muni_norm}, {estado_norm}, {pais_norm}"
                )

    password_hasheada = hashear_password(password)

    nuevo_user = {
        "id_usuario": norm(id_usuario),
        "nombre": norm(nombre),
        "passworduser": password_hasheada,
        "rol": rol_norm,
        "nombre_pais": pais_norm,
        "nombre_estado": estado_norm,
        "nombre_municipio": muni_norm,
        "direccion": dir_norm,
    }
    res = sb.table("usuarios").insert(nuevo_user).execute()
    return res.data[0]


def obtener_usuario(id_usuario, client=None):
    # Busca un usuario por su identificador o devuelve None si no existe
    sb = client or get_client()
    res = (
        sb.table("usuarios")
        .select("*")
        .eq("id_usuario", norm(id_usuario))
        .limit(1)
        .execute()
    )
    return res.data[0] if res.data else None


def iniciar_sesion(id_usuario, password_ingresada, client=None):
    # Valida existencia del usuario y su contraseña; devuelve el registro o None
    usuario = obtener_usuario(id_usuario, client=client)
    if not usuario:
        return None

    if verificar_password(password_ingresada, usuario.get("passworduser")):
        return usuario

    return None


# ---------------------------------------------------------------------------
# VEHÍCULOS
# ---------------------------------------------------------------------------

def crear_vehiculo(placa, tipo_vehiculo, modelo, estado_operativo="DISPONIBLE", client=None):
    # Inserta una unidad en vehículos con los campos de texto normalizados
    sb = client or get_client()

    nuevo_vehiculo = {
        "placa": norm(placa),
        "tipo_vehiculo": norm(tipo_vehiculo),
        "modelo": norm(modelo),
        "estadooperativo": norm(estado_operativo),
    }

    res = sb.table("vehiculos").insert(nuevo_vehiculo).execute()
    return res.data[0]


def listar_vehiculos(estado_operativo=None, tipo_vehiculo=None, client=None):
    # Lista vehículos con filtros opcionales por estado operativo o tipo
    sb = client or get_client()
    query = sb.table("vehiculos").select("*")

    if estado_operativo:
        query = query.eq("estadooperativo", norm(estado_operativo))

    if tipo_vehiculo:
        query = query.eq("tipo_vehiculo", norm(tipo_vehiculo))

    res = query.order("id_vehiculo").execute()
    return res.data or []


def obtener_vehiculo_por_placa(placa, client=None):
    # Recupera un vehículo exacto por placa o devuelve None
    sb = client or get_client()
    res = (
        sb.table("vehiculos")
        .select("*")
        .eq("placa", norm(placa))
        .limit(1)
        .execute()
    )
    return res.data[0] if res.data else None


def actualizar_estado_vehiculo(id_vehiculo, nuevo_estado, client=None):
    # Actualiza el estado operativo de un vehículo existente
    sb = client or get_client()
    res = (
        sb.table("vehiculos")
        .update({"estadooperativo": norm(nuevo_estado)})
        .eq("id_vehiculo", int(id_vehiculo))
        .execute()
    )
    if not res.data:
        raise LookupError(f"No se encontró vehículo con id_vehiculo={id_vehiculo}")
    return res.data[0]


# ---------------------------------------------------------------------------
# ENVÍOS
# ---------------------------------------------------------------------------

def crear_envio(
    id_cliente,
    id_vehiculo,
    pais_origen,
    estado_origen,
    municipio_origen,
    pais_destino,
    estado_destino,
    municipio_destino,
    distancia,
    eta_estimado_min,
    tiempo_salida,
    tiempo_entrega,
    estado_envio="EN CAMINO",
    duracion_real_min=None,
    client=None,
):
    # Valida cliente, vehículo y rutas geográficas antes de crear el envío
    sb = client or get_client()

    cliente_norm = norm(id_cliente)
    if not obtener_usuario(cliente_norm, client=sb):
        raise ValueError(f"No existe el usuario/cliente: {cliente_norm}")

    veh_res = (
        sb.table("vehiculos")
        .select("id_vehiculo")
        .eq("id_vehiculo", int(id_vehiculo))
        .limit(1)
        .execute()
    )
    if not veh_res.data:
        raise ValueError(f"No existe vehículo con id_vehiculo={id_vehiculo}")

    p_orig, e_orig, m_orig = norm(pais_origen), norm(estado_origen), norm(municipio_origen)
    p_dest, e_dest, m_dest = norm(pais_destino), norm(estado_destino), norm(municipio_destino)

    if not validar_ubicacion(p_orig, e_orig, m_orig, client=sb):
        raise ValueError(f"Origen no válido en catálogo: {m_orig}, {e_orig}, {p_orig}")

    if not validar_ubicacion(p_dest, e_dest, m_dest, client=sb):
        raise ValueError(f"Destino no válido en catálogo: {m_dest}, {e_dest}, {p_dest}")

    # Acepta tanto objetos datetime/date como cadenas ISO
    salida_iso = tiempo_salida.isoformat() if hasattr(tiempo_salida, "isoformat") else str(tiempo_salida)
    entrega_iso = tiempo_entrega.isoformat() if hasattr(tiempo_entrega, "isoformat") else str(tiempo_entrega)

    nuevo_envio = {
        "id_cliente": cliente_norm,
        "id_vehiculo": int(id_vehiculo),
        "pais_origen": p_orig,
        "estado_origen": e_orig,
        "municipio_origen": m_orig,
        "pais_destino": p_dest,
        "estado_destino": e_dest,
        "municipio_destino": m_dest,
        "distancia": round(float(distancia), 2),
        "estado_envio": norm(estado_envio),
        "eta_estimado_min": float(eta_estimado_min),
        "tiempo_salida": salida_iso,
        "tiempo_entrega": entrega_iso,
        "duracion_real_min": float(duracion_real_min) if duracion_real_min is not None else None,
    }

    res = sb.table("envios").insert(nuevo_envio).execute()
    return res.data[0]


def listar_envios(estado_envio=None, id_cliente=None, client=None):
    # Lista envíos ordenados del más reciente al más antiguo con filtros opcionales
    sb = client or get_client()
    query = sb.table("envios").select("*")

    if estado_envio:
        query = query.eq("estado_envio", norm(estado_envio))

    if id_cliente:
        query = query.eq("id_cliente", norm(id_cliente))

    res = query.order("id_envio", desc=True).execute()
    return res.data or []


def actualizar_estado_envio(
    id_envio,
    nuevo_estado,
    duracion_real_min=None,
    tiempo_entrega=None,
    client=None,
):
    # Cambia el estado de un envío y calcula duracion_real_min al entregar si no se pasa
    sb = client or get_client()
    estado_norm = norm(nuevo_estado)

    actual_res = (
        sb.table("envios")
        .select("*")
        .eq("id_envio", int(id_envio))
        .limit(1)
        .execute()
    )
    if not actual_res.data:
        raise LookupError(f"No se encontró envío con id_envio={id_envio}")

    actual = actual_res.data[0]
    cambios = {"estado_envio": estado_norm}

    if tiempo_entrega is not None:
        cambios["tiempo_entrega"] = (
            tiempo_entrega.isoformat()
            if hasattr(tiempo_entrega, "isoformat")
            else str(tiempo_entrega)
        )

    if duracion_real_min is not None:
        cambios["duracion_real_min"] = round(float(duracion_real_min), 2)
    elif estado_norm == "ENTREGADO" and actual.get("tiempo_salida"):
        fin_valor = cambios.get("tiempo_entrega") or actual.get("tiempo_entrega")
        if fin_valor:
            fin_dt = (
                fin_valor
                if hasattr(fin_valor, "timestamp")
                else datetime.fromisoformat(str(fin_valor))
            )
            ini_dt = datetime.fromisoformat(str(actual["tiempo_salida"]))
            cambios["duracion_real_min"] = round(
                (fin_dt - ini_dt).total_seconds() / 60.0, 2
            )

    res = (
        sb.table("envios")
        .update(cambios)
        .eq("id_envio", int(id_envio))
        .execute()
    )
    return res.data[0]


# ---------------------------------------------------------------------------
# ANALÍTICA CON PANDAS
# ---------------------------------------------------------------------------

def obtener_envios_df(client=None):
    # Carga la vista analítica en un DataFrame y calcula métricas base de rendimiento
    sb = client or get_client()
    res = (
        sb.table("vista_envios_analitica")
        .select("*")
        .order("id_envio")
        .execute()
    )
    df = pd.DataFrame(res.data or [])

    if df.empty:
        return df

    for col in ["distancia", "eta_estimado_min", "duracion_real_min"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    for col in ["tiempo_salida", "tiempo_entrega"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    # Minutos invertidos por kilómetro recorrido
    if "distancia" in df.columns and "duracion_real_min" in df.columns:
        df["min_por_km"] = (
            df["duracion_real_min"] / df["distancia"].replace(0, pd.NA)
        ).round(2)

    # Diferencia entre duración real y estimación inicial (positivo = retraso)
    if "eta_estimado_min" in df.columns and "duracion_real_min" in df.columns:
        df["desvio_eta_min"] = (
            df["duracion_real_min"] - df["eta_estimado_min"]
        ).round(2)

    return df


# ---------------------------------------------------------------------------
# VACIAR BASE DE DATOS
# ---------------------------------------------------------------------------


def limpiar_base_datos(incluir_catalogos=False, client=None):
    # Vacía tablas operativas en orden seguro y, si se pide, los catálogos geográficos
    sb = client or get_client()

    # Primero envíos por dependencia con usuarios y vehículos
    sb.table("envios").delete().neq("id_envio", -1).execute()
    sb.table("vehiculos").delete().neq("id_vehiculo", -1).execute()
    sb.table("usuarios").delete().not_.is_("id_usuario", "null").execute()

    if incluir_catalogos:
        sb.table("municipios").delete().not_.is_("nombre", "null").execute()
        sb.table("estados").delete().not_.is_("nombre", "null").execute()
        sb.table("paises").delete().not_.is_("nombre", "null").execute()

    return True