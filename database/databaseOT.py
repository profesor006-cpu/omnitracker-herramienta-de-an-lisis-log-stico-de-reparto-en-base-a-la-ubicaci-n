import hashlib
import hmac
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
import pandas as pd
from supabase import Client, create_client

_ENV_RUTA_LOCAL = Path(__file__).resolve().parent / ".env"
if _ENV_RUTA_LOCAL.exists():  # Valida si existe .env en database/ para cargar sus variables
    load_dotenv(_ENV_RUTA_LOCAL)
else:  # Si no está ahí, busca .env en la ruta de trabajo actual
    load_dotenv()


def norm(valor):
    if not valor:  # Valida si el valor está vacío o es None para devolver cadena vacía
        return ""
    return " ".join(str(valor).strip().upper().split())


# Convierte fechas/horas a string ISO o a None si vienen vacías o como texto "None"/"null"
def _normalizar_fecha_iso(valor):
    if valor is None:  # Valida si es None para guardar NULL en base de datos
        return None
    if hasattr(valor, "isoformat"):  # Valida si es fecha/hora para convertirla a formato ISO
        return valor.isoformat()
    texto = str(valor).strip()
    if not texto or texto.lower() in ("none", "null", "nan"):  # Valida texto vacío o nulo para devolver None
        return None
    return texto


def get_client():
    url_supabase = os.getenv("SUPABASE_URL")
    clave_supabase = os.getenv("SUPABASE_KEY")

    if not url_supabase or not clave_supabase:  # Valida que existan credenciales antes de conectar a Supabase
        raise ValueError("Faltan SUPABASE_URL o SUPABASE_KEY en el archivo .env")

    return create_client(url_supabase, clave_supabase)


# Convierte minutos a un dict y texto en formato días, horas, minutos y segundos
def minutos_a_dhms(minutos):
    if minutos is None or pd.isna(minutos):  # Valida si el valor es nulo o NaN para no formatear
        return None

    total_segundos = max(0, int(round(float(minutos) * 60)))
    dias_calculados, resto_segundos = divmod(total_segundos, 86_400)
    horas_calculadas, resto_segundos = divmod(resto_segundos, 3_600)
    minutos_calculados, segundos_calculados = divmod(resto_segundos, 60)

    return {
        "dias": dias_calculados,
        "horas": horas_calculadas,
        "minutos": minutos_calculados,
        "segundos": segundos_calculados,
        "texto": (
            f"{dias_calculados}d {horas_calculadas:02d}h "
            f"{minutos_calculados:02d}m {segundos_calculados:02d}s"
        ),
    }


# Añade el ETA formateado para mostrar en menús o vistas sin alterar el registro de la BD
def formatear_envio_para_vista(envio):
    envio_formateado = dict(envio)
    desglose_eta = minutos_a_dhms(envio_formateado.get("eta_estimado_min"))
    envio_formateado["eta_dhms"] = desglose_eta["texto"] if desglose_eta else "N/A"
    return envio_formateado


# ---------------------------------------------------------------------------
# GEOGRAFÍA
# ---------------------------------------------------------------------------


def validar_ubicacion(pais, estado, municipio, client=None):
    cliente_bd = client or get_client()
    consulta_ubicacion = (
        cliente_bd.table("municipios")
        .select("nombre")
        .eq("nombre_pais", norm(pais))
        .eq("nombre_estado", norm(estado))
        .eq("nombre", norm(municipio))
        .limit(1)
        .execute()
    )
    return bool(consulta_ubicacion.data)


def listar_paises(client=None):
    cliente_bd = client or get_client()
    consulta_paises = cliente_bd.table("paises").select("nombre").order("nombre").execute()
    return [fila["nombre"] for fila in (consulta_paises.data or [])]


def listar_estados(pais, client=None):
    cliente_bd = client or get_client()
    consulta_estados = (
        cliente_bd.table("estados")
        .select("nombre")
        .eq("nombre_pais", norm(pais))
        .order("nombre")
        .execute()
    )
    return [fila["nombre"] for fila in (consulta_estados.data or [])]


def listar_municipios(pais, estado, client=None):
    cliente_bd = client or get_client()
    consulta_municipios = (
        cliente_bd.table("municipios")
        .select("nombre")
        .eq("nombre_pais", norm(pais))
        .eq("nombre_estado", norm(estado))
        .order("nombre")
        .execute()
    )
    return [fila["nombre"] for fila in (consulta_municipios.data or [])]


# ---------------------------------------------------------------------------
# USUARIOS Y CONTRASEÑAS
# ---------------------------------------------------------------------------


# Usa 100k iteraciones PBKDF2 con sal aleatoria para evitar hashes idénticos
def hashear_password(password_plana):
    pista_aleatoria = os.urandom(16)
    clave_en_bytes = password_plana.encode("utf-8")
    huella_generada = hashlib.pbkdf2_hmac(
        "sha256", clave_en_bytes, pista_aleatoria, 100_000
    )
    return f"{pista_aleatoria.hex()}${huella_generada.hex()}"


def verificar_password(password_plana, password_guardada):
    if not password_guardada or "$" not in password_guardada:  # Valida formato sal$hash para evitar errores al dividir
        return False

    pista_guardada_hex, huella_guardada_hex = password_guardada.split("$", 1)
    pista_en_bytes = bytes.fromhex(pista_guardada_hex)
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
    cliente_bd = client or get_client()
    rol_normalizado = norm(rol)

    if rol_normalizado not in ("OPERADOR", "CLIENTE"):  # Valida que el rol sea OPERADOR o CLIENTE
        raise ValueError(f"Rol inválido: {rol}. Solo se permite OPERADOR o CLIENTE.")

    pais_normalizado = None
    estado_normalizado = None
    municipio_normalizado = None
    direccion_normalizada = None

    if rol_normalizado == "CLIENTE":  # Valida y normaliza ubicación solo si el usuario es CLIENTE
        pais_normalizado = norm(pais) or None
        estado_normalizado = norm(estado) or None
        municipio_normalizado = norm(municipio) or None
        direccion_normalizada = norm(direccion) or None

        if any(  # Valida si se envió al menos un dato de ubicación
            campo is not None
            for campo in (pais_normalizado, estado_normalizado, municipio_normalizado)
        ):
            if not (pais_normalizado and estado_normalizado and municipio_normalizado):  # Exige país, estado y municipio completos
                raise ValueError(
                    "Si envías ubicación, debes indicar país, estado y municipio completos."
                )
            if not validar_ubicacion(  # Verifica que la ubicación exista en el catálogo
                pais_normalizado, estado_normalizado, municipio_normalizado, client=cliente_bd
            ):
                raise ValueError(
                    f"Ubicación no válida en catálogo: {municipio_normalizado}, "
                    f"{estado_normalizado}, {pais_normalizado}"
                )

    password_hasheada = hashear_password(password)

    datos_usuario = {
        "id_usuario": norm(id_usuario),
        "nombre": norm(nombre),
        "passworduser": password_hasheada,
        "rol": rol_normalizado,
        "nombre_pais": pais_normalizado,
        "nombre_estado": estado_normalizado,
        "nombre_municipio": municipio_normalizado,
        "direccion": direccion_normalizada,
    }
    insercion_usuario = cliente_bd.table("usuarios").insert(datos_usuario).execute()
    return insercion_usuario.data[0]


def obtener_usuario(id_usuario, client=None):
    cliente_bd = client or get_client()
    consulta_usuario = (
        cliente_bd.table("usuarios")
        .select("*")
        .eq("id_usuario", norm(id_usuario))
        .limit(1)
        .execute()
    )
    return consulta_usuario.data[0] if consulta_usuario.data else None


def iniciar_sesion(id_usuario, password_ingresada, client=None):
    usuario_encontrado = obtener_usuario(id_usuario, client=client)
    if not usuario_encontrado:  # Valida si el usuario existe antes de comprobar clave
        return None

    if verificar_password(password_ingresada, usuario_encontrado.get("passworduser")):  # Valida contraseña contra el hash guardado
        return usuario_encontrado

    return None


# ---------------------------------------------------------------------------
# VEHÍCULOS
# ---------------------------------------------------------------------------


def crear_vehiculo(placa, tipo_vehiculo, modelo, estado_operativo="DISPONIBLE", client=None):
    cliente_bd = client or get_client()

    datos_vehiculo = {
        "placa": norm(placa),
        "tipo_vehiculo": norm(tipo_vehiculo),
        "modelo": norm(modelo),
        "estadooperativo": norm(estado_operativo),
    }

    insercion_vehiculo = cliente_bd.table("vehiculos").insert(datos_vehiculo).execute()
    return insercion_vehiculo.data[0]


def listar_vehiculos(estado_operativo=None, tipo_vehiculo=None, client=None):
    cliente_bd = client or get_client()
    consulta_vehiculos = cliente_bd.table("vehiculos").select("*")

    if estado_operativo:  # Filtra vehículos por estado operativo si se indica
        consulta_vehiculos = consulta_vehiculos.eq(
            "estadooperativo", norm(estado_operativo)
        )

    if tipo_vehiculo:  # Filtra vehículos por tipo si se indica
        consulta_vehiculos = consulta_vehiculos.eq("tipo_vehiculo", norm(tipo_vehiculo))

    resultado_vehiculos = consulta_vehiculos.order("id_vehiculo").execute()
    return resultado_vehiculos.data or []


def obtener_vehiculo_por_placa(placa, client=None):
    cliente_bd = client or get_client()
    consulta_placa = (
        cliente_bd.table("vehiculos")
        .select("*")
        .eq("placa", norm(placa))
        .limit(1)
        .execute()
    )
    return consulta_placa.data[0] if consulta_placa.data else None


def actualizar_estado_vehiculo(id_vehiculo, nuevo_estado, client=None):
    cliente_bd = client or get_client()
    actualizacion_vehiculo = (
        cliente_bd.table("vehiculos")
        .update({"estadooperativo": norm(nuevo_estado)})
        .eq("id_vehiculo", int(id_vehiculo))
        .execute()
    )
    if not actualizacion_vehiculo.data:  # Valida que exista el vehículo actualizado
        raise LookupError(f"No se encontró vehículo con id_vehiculo={id_vehiculo}")
    return actualizacion_vehiculo.data[0]


# ---------------------------------------------------------------------------
# ENVÍOS Y CÁLCULO DE ETA
# ---------------------------------------------------------------------------


# Calcula un ETA inicial aproximado según distancia, alcance geográfico y tipo de vehículo
def calcular_eta_defecto(
    distancia,
    pais_origen,
    estado_origen,
    municipio_origen,
    pais_destino,
    estado_destino,
    municipio_destino,
    tipo_vehiculo="",
    eta_defecto_min=120.0,
):
    p_orig, e_orig, m_orig = (
        norm(pais_origen),
        norm(estado_origen),
        norm(municipio_origen),
    )
    p_dest, e_dest, m_dest = (
        norm(pais_destino),
        norm(estado_destino),
        norm(municipio_destino),
    )
    veh = norm(tipo_vehiculo)

    km_raw = None
    if distancia is not None and str(distancia).strip().lower() not in (  # Valida que distancia no sea vacía ni texto nulo
        "",
        "none",
        "null",
        "nan",
    ):
        km_raw = max(0.0, float(distancia))  # Convierte a float y evita distancias negativas

    if km_raw is None:  # Sin distancia válida, devuelve el ETA base por defecto
        return round(max(0.0, float(eta_defecto_min)), 2)

    if "MOTO" in veh:  # Moto: mayor ritmo min/km en ciudad y menor margen fijo
        min_por_km, margen_fijo = 2.2, 15.0
    elif any(palabra in veh for palabra in ("CAMION", "PESADO", "CARGA", "FURGON")):  # Carga: menor min/km en vía, mayor margen fijo
        min_por_km, margen_fijo = 1.35, 35.0
    else:  # Vehículo estándar/otro: ritmo y margen intermedios
        min_por_km, margen_fijo = 1.75, 20.0

    if p_orig and p_dest and p_orig != p_dest:  # Distinto país: aplica mayor factor y recargo internacional
        factor_ambito, recargo_fijo = 1.55, 60.0
    elif e_orig and e_dest and e_orig != e_dest:  # Distinto estado (mismo país): aplica recargo interestatal moderado
        factor_ambito, recargo_fijo = 1.25, 25.0
    elif m_orig and m_dest and m_orig != m_dest:  # Distinto municipio (mismo estado): aplica recargo leve
        factor_ambito, recargo_fijo = 1.05, 5.0
    else:  # Misma ubicación/municipio: sin recargo adicional
        factor_ambito, recargo_fijo = 1.0, 0.0

    eta_min = (km_raw * min_por_km + margen_fijo) * factor_ambito + recargo_fijo
    piso_minimo = 20.0 if (p_orig == p_dest and e_orig == e_dest) else 45.0  # Define piso mínimo mayor si cambia de estado/país
    return round(max(piso_minimo, eta_min), 2)


# Promedia duracion_real_min de envíos ENTREGADOS por tipo_vehiculo (municipio -> estado -> país)
# o calcula un ETA por defecto según distancia, ruta y vehículo si aún no hay historial
def calcular_eta_politica(
    id_vehiculo,
    pais_origen,
    estado_origen,
    municipio_origen,
    pais_destino,
    estado_destino,
    municipio_destino,
    eta_defecto_min=120.0,
    distancia=None,
    client=None,
):
    cliente_bd = client or get_client()

    pais_dest_norm = norm(pais_destino)
    estado_dest_norm = norm(estado_destino)
    municipio_dest_norm = norm(municipio_destino)

    consulta_vehiculo_actual = (
        cliente_bd.table("vehiculos")
        .select("id_vehiculo, tipo_vehiculo")
        .eq("id_vehiculo", int(id_vehiculo))
        .limit(1)
        .execute()
    )
    tipo_vehiculo_actual = (
        norm(consulta_vehiculo_actual.data[0]["tipo_vehiculo"])
        if consulta_vehiculo_actual.data
        else ""
    )

    consulta_envios_pais = (
        cliente_bd.table("envios")
        .select("id_vehiculo, pais_destino, estado_destino, municipio_destino, duracion_real_min")
        .eq("pais_destino", pais_dest_norm)
        .eq("estado_envio", "ENTREGADO")
        .not_.is_("duracion_real_min", "null")
        .execute()
    )
    envios_entregados = consulta_envios_pais.data or []

    consulta_todos_vehiculos = (
        cliente_bd.table("vehiculos").select("id_vehiculo, tipo_vehiculo").execute()
    )
    mapa_tipo_por_vehiculo = {
        int(vehiculo["id_vehiculo"]): norm(vehiculo["tipo_vehiculo"])
        for vehiculo in (consulta_todos_vehiculos.data or [])
    }

    if envios_entregados and tipo_vehiculo_actual:  # Valida si hay entregas previas y tipo de vehículo conocido
        df_envios = pd.DataFrame(envios_entregados)
        df_envios["tipo_vehiculo"] = df_envios["id_vehiculo"].map(
            lambda veh_id: mapa_tipo_por_vehiculo.get(int(veh_id), "")
            if pd.notna(veh_id)
            else ""
        )
        df_envios["duracion_real_min"] = pd.to_numeric(
            df_envios["duracion_real_min"], errors="coerce"
        )
        df_envios = df_envios[
            df_envios["duracion_real_min"].notna() & (df_envios["duracion_real_min"] >= 0)
        ]

        envios_mismo_tipo = df_envios[df_envios["tipo_vehiculo"] == tipo_vehiculo_actual]

        if not envios_mismo_tipo.empty:  # Valida si existen entregas históricas para el mismo tipo de vehículo
            envios_mismo_municipio = envios_mismo_tipo[
                (envios_mismo_tipo["estado_destino"] == estado_dest_norm)
                & (envios_mismo_tipo["municipio_destino"] == municipio_dest_norm)
            ]
            if not envios_mismo_municipio.empty:  # Prioriza promedio exacto del mismo municipio y estado
                return round(float(envios_mismo_municipio["duracion_real_min"].mean()), 2)

            envios_mismo_estado = envios_mismo_tipo[
                envios_mismo_tipo["estado_destino"] == estado_dest_norm
            ]
            if not envios_mismo_estado.empty:  # Si no hay del municipio, promedia por estado
                return round(float(envios_mismo_estado["duracion_real_min"].mean()), 2)

            return round(float(envios_mismo_tipo["duracion_real_min"].mean()), 2)

    return calcular_eta_defecto(
        distancia=distancia,
        pais_origen=pais_origen,
        estado_origen=estado_origen,
        municipio_origen=municipio_origen,
        pais_destino=pais_destino,
        estado_destino=estado_destino,
        municipio_destino=municipio_destino,
        tipo_vehiculo=tipo_vehiculo_actual,
        eta_defecto_min=eta_defecto_min,
    )


# Crea el envío anulando eta_estimado_min y asignando el promedio o el ETA por defecto calculado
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
    _ = eta_estimado_min
    cliente_bd = client or get_client()

    cliente_normalizado = norm(id_cliente)
    if not obtener_usuario(cliente_normalizado, client=cliente_bd):  # Valida que el cliente exista en usuarios
        raise ValueError(f"No existe el usuario/cliente: {cliente_normalizado}")

    consulta_vehiculo = (
        cliente_bd.table("vehiculos")
        .select("id_vehiculo")
        .eq("id_vehiculo", int(id_vehiculo))
        .limit(1)
        .execute()
    )
    if not consulta_vehiculo.data:  # Valida que el vehículo exista en vehiculos
        raise ValueError(f"No existe vehículo con id_vehiculo={id_vehiculo}")

    pais_orig_norm = norm(pais_origen)
    estado_orig_norm = norm(estado_origen)
    municipio_orig_norm = norm(municipio_origen)
    pais_dest_norm = norm(pais_destino)
    estado_dest_norm = norm(estado_destino)
    municipio_dest_norm = norm(municipio_destino)

    if not validar_ubicacion(  # Valida que el origen exista en el catálogo geográfico
        pais_orig_norm, estado_orig_norm, municipio_orig_norm, client=cliente_bd
    ):
        raise ValueError(
            f"Origen no válido en catálogo: {municipio_orig_norm}, "
            f"{estado_orig_norm}, {pais_orig_norm}"
        )

    if not validar_ubicacion(  # Valida que el destino exista en el catálogo geográfico
        pais_dest_norm, estado_dest_norm, municipio_dest_norm, client=cliente_bd
    ):
        raise ValueError(
            f"Destino no válido en catálogo: {municipio_dest_norm}, "
            f"{estado_dest_norm}, {pais_dest_norm}"
        )

    distancia_normalizada = round(max(0.0, float(distancia)), 2)

    eta_promedio_min = calcular_eta_politica(
        id_vehiculo=id_vehiculo,
        pais_origen=pais_orig_norm,
        estado_origen=estado_orig_norm,
        municipio_origen=municipio_orig_norm,
        pais_destino=pais_dest_norm,
        estado_destino=estado_dest_norm,
        municipio_destino=municipio_dest_norm,
        distancia=distancia_normalizada,
        client=cliente_bd,
    )

    estado_norm = norm(estado_envio)
    salida_iso = _normalizar_fecha_iso(tiempo_salida)
    entrega_iso = _normalizar_fecha_iso(tiempo_entrega)

    if estado_norm == "ENTREGADO" and entrega_iso is None:  # Asigna hora actual si nace ENTREGADO sin fecha de entrega
        entrega_iso = datetime.now().isoformat()

    duracion_normalizada = None
    if duracion_real_min is not None and str(duracion_real_min).strip().lower() not in (  # Valida si duracion_real_min viene informada
        "",
        "none",
        "null",
        "nan",
    ):
        duracion_normalizada = round(max(0.0, float(duracion_real_min)), 2)

    datos_envio = {
        "id_cliente": cliente_normalizado,
        "id_vehiculo": int(id_vehiculo),
        "pais_origen": pais_orig_norm,
        "estado_origen": estado_orig_norm,
        "municipio_origen": municipio_orig_norm,
        "pais_destino": pais_dest_norm,
        "estado_destino": estado_dest_norm,
        "municipio_destino": municipio_dest_norm,
        "distancia": distancia_normalizada,
        "estado_envio": estado_norm,
        "eta_estimado_min": eta_promedio_min,
        "tiempo_salida": salida_iso,
        "tiempo_entrega": entrega_iso,
        "duracion_real_min": duracion_normalizada,
    }

    insercion_envio = cliente_bd.table("envios").insert(datos_envio).execute()
    return insercion_envio.data[0]


def listar_envios(estado_envio=None, id_cliente=None, client=None):
    cliente_bd = client or get_client()
    consulta_envios = cliente_bd.table("envios").select("*")

    if estado_envio:  # Filtra envíos por estado si se especifica
        consulta_envios = consulta_envios.eq("estado_envio", norm(estado_envio))

    if id_cliente:  # Filtra envíos por cliente si se especifica
        consulta_envios = consulta_envios.eq("id_cliente", norm(id_cliente))

    resultado_envios = consulta_envios.order("id_envio", desc=True).execute()
    return resultado_envios.data or []


# Al entregar, registra hora actual si no se indica y calcula duracion_real_min contra salida
def actualizar_estado_envio(
    id_envio,
    nuevo_estado,
    duracion_real_min=None,
    tiempo_entrega=None,
    client=None,
):
    cliente_bd = client or get_client()
    estado_normalizado = norm(nuevo_estado)

    consulta_actual = (
        cliente_bd.table("envios")
        .select("*")
        .eq("id_envio", int(id_envio))
        .limit(1)
        .execute()
    )
    if not consulta_actual.data:  # Valida que el envío exista antes de actualizar
        raise LookupError(f"No se encontró envío con id_envio={id_envio}")

    envio_actual = consulta_actual.data[0]
    campos_actualizar = {"estado_envio": estado_normalizado}

    fecha_salida_raw = envio_actual.get("tiempo_salida")
    fecha_salida_dt = (
        datetime.fromisoformat(str(fecha_salida_raw)) if fecha_salida_raw else None
    )

    fecha_entrega_dt = None
    if tiempo_entrega is not None:  # Usa la fecha/hora de entrega enviada si existe
        fecha_entrega_dt = (
            tiempo_entrega
            if hasattr(tiempo_entrega, "timestamp")
            else datetime.fromisoformat(str(tiempo_entrega))
        )
    elif estado_normalizado == "ENTREGADO":  # Si pasa a ENTREGADO sin fecha, toma la hora actual
        if fecha_salida_dt is not None and fecha_salida_dt.tzinfo is not None:  # Conserva zona horaria de salida si la trae
            fecha_entrega_dt = datetime.now(fecha_salida_dt.tzinfo)
        else:
            fecha_entrega_dt = datetime.now()

    if fecha_entrega_dt is not None:  # Guarda tiempo_entrega si se determinó una fecha válida
        campos_actualizar["tiempo_entrega"] = fecha_entrega_dt.isoformat()

    if (  # Calcula duracion_real_min al entregar si hay salida y entrega disponibles
        estado_normalizado == "ENTREGADO"
        and fecha_salida_dt is not None
        and fecha_entrega_dt is not None
    ):
        if fecha_salida_dt.tzinfo is not None and fecha_entrega_dt.tzinfo is None:  # Alinea tzinfo si salida tiene zona y entrega no
            fecha_entrega_dt = fecha_entrega_dt.replace(tzinfo=fecha_salida_dt.tzinfo)
        elif fecha_salida_dt.tzinfo is None and fecha_entrega_dt.tzinfo is not None:  # Alinea tzinfo si entrega tiene zona y salida no
            fecha_salida_dt = fecha_salida_dt.replace(tzinfo=fecha_entrega_dt.tzinfo)

        minutos_reales = max(
            0.0, (fecha_entrega_dt - fecha_salida_dt).total_seconds() / 60.0
        )
        campos_actualizar["duracion_real_min"] = round(minutos_reales, 2)
    elif duracion_real_min is not None:  # Si se pasa duración manual, la guarda normalizada
        campos_actualizar["duracion_real_min"] = round(
            max(0.0, float(duracion_real_min)), 2
        )

    actualizacion_envio = (
        cliente_bd.table("envios")
        .update(campos_actualizar)
        .eq("id_envio", int(id_envio))
        .execute()
    )
    return actualizacion_envio.data[0]


# ---------------------------------------------------------------------------
# ANALÍTICA CON PANDAS
# ---------------------------------------------------------------------------


def obtener_envios_df(client=None):
    cliente_bd = client or get_client()
    consulta_vista = (
        cliente_bd.table("vista_envios_analitica")
        .select("*")
        .order("id_envio")
        .execute()
    )
    df_envios = pd.DataFrame(consulta_vista.data or [])

    if df_envios.empty:  # Devuelve DataFrame vacío sin calcular columnas si no hay filas
        return df_envios

    for columna_numerica in ["distancia", "eta_estimado_min", "duracion_real_min"]:
        if columna_numerica in df_envios.columns:  # Convierte columna numérica si existe en el DataFrame
            df_envios[columna_numerica] = pd.to_numeric(
                df_envios[columna_numerica], errors="coerce"
            )

    for columna_fecha in ["tiempo_salida", "tiempo_entrega"]:
        if columna_fecha in df_envios.columns:  # Convierte columna de fecha a datetime si existe
            df_envios[columna_fecha] = pd.to_datetime(
                df_envios[columna_fecha], errors="coerce"
            )

    if "distancia" in df_envios.columns and "duracion_real_min" in df_envios.columns:  # Calcula min_por_km si están ambas columnas
        df_envios["min_por_km"] = (
            df_envios["duracion_real_min"] / df_envios["distancia"].replace(0, pd.NA)
        ).round(2)

    if (  # Calcula desvio_eta_min si están eta_estimado_min y duracion_real_min
        "eta_estimado_min" in df_envios.columns
        and "duracion_real_min" in df_envios.columns
    ):
        df_envios["desvio_eta_min"] = (
            df_envios["duracion_real_min"] - df_envios["eta_estimado_min"]
        ).round(2)

    return df_envios


# ---------------------------------------------------------------------------
# VACIAR BASE DE DATOS
# ---------------------------------------------------------------------------


# Borra primero envíos por claves foráneas con usuarios y vehículos
def limpiar_base_datos(incluir_catalogos=False, client=None):
    cliente_bd = client or get_client()

    cliente_bd.table("envios").delete().neq("id_envio", -1).execute()
    cliente_bd.table("vehiculos").delete().neq("id_vehiculo", -1).execute()
    cliente_bd.table("usuarios").delete().not_.is_("id_usuario", "null").execute()

    if incluir_catalogos:  # Borra catálogos geográficos solo si se solicita explícitamente
        cliente_bd.table("municipios").delete().not_.is_("nombre", "null").execute()
        cliente_bd.table("estados").delete().not_.is_("nombre", "null").execute()
        cliente_bd.table("paises").delete().not_.is_("nombre", "null").execute()

    return True
