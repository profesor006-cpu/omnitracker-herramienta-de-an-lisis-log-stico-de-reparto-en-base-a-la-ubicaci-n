import time
import streamlit as st

# Catálogo base de ubicaciones (compatibles con tablas estados y municipios)
UBICACIONES_CATALOGO = {
    "Distrito Capital": ["Libertador"],
    "Miranda": ["Chacao", "Baruta", "Sucre", "El Hatillo"],
    "Carabobo": ["Valencia", "Naguanagua"],
    "Zulia": ["Maracaibo", "San Francisco"],
    "Mérida": ["Libertador (Mérida)"],
}

ESTADOS_VEHICULO = ["Disponible", "En Camino", "Retornando", "Mantenimiento", "Extraviado"]
TIPOS_VEHICULO = ["Dron", "Moto", "Furgoneta", "Camión"]


def _inicializar_bd_demo():
    """Simula la estructura JSON/BD de SkyTrack + BD Omnitracker en memoria."""
    ahora = time.time()
    return {
        "config": {
            "token_operador": "SKYTRACK2026",
            "eta_defecto_minutos": 45,
            "umbral_extravio_minutos": 180,
        },
        "usuarios": {
            "clientes": [
                {
                    "id": "CLI-001",
                    "nombre": "María Pérez",
                    "contrasena": "1234",
                    "estado": "Miranda",
                    "municipio": "Chacao",
                    "direccion": "Av. Francisco de Miranda, Torre Este, Piso 4",
                },
                {
                    "id": "CLI-002",
                    "nombre": "Carlos Gómez",
                    "contrasena": "1234",
                    "estado": "Distrito Capital",
                    "municipio": "Libertador",
                    "direccion": "Av. Universidad, Edif. Centro, Apto 12",
                },
            ],
            "operadores": [
                {
                    "id": "OPE-001",
                    "nombre": "Anthony Prado (Admin)",
                    "contrasena": "1234",
                }
            ],
        },
        "vehiculos": [
            {"id": "UNT-01", "placa": "DRN-350A", "tipo": "Dron", "modelo": "DJI Matrice 350", "estado": "En Camino", "envio_activo_id": "ENV-001"},
            {"id": "UNT-02", "placa": "DRN-030B", "tipo": "Dron", "modelo": "DJI FlyCart 30", "estado": "Disponible", "envio_activo_id": None},
            {"id": "UNT-03", "placa": "AB421CD", "tipo": "Moto", "modelo": "Yamaha FZ-25", "estado": "Retornando", "envio_activo_id": "ENV-002"},
            {"id": "UNT-04", "placa": "DRN-900C", "tipo": "Dron", "modelo": "Autel Dragonfish", "estado": "En Camino", "envio_activo_id": "ENV-003"},
        ],
        "envios": [
            {
                "id": "ENV-001",
                "vehiculo_id": "UNT-01",
                "cliente_id": "CLI-001",
                "estado_destino": "Miranda",
                "municipio_destino": "Chacao",
                "direccion_destino": "Av. Francisco de Miranda, Torre Este, Piso 4",
                "estado_envio": "En Camino",
                "timestamp_salida": ahora - (18 * 60),
                "timestamp_entrega": None,
                "timestamp_retorno": None,
                "eta_minutos": 25.0,
                "tiempo_real_minutos": None,
                "operador_id": "OPE-001",
            },
            {
                "id": "ENV-002",
                "vehiculo_id": "UNT-03",
                "cliente_id": "CLI-002",
                "estado_destino": "Distrito Capital",
                "municipio_destino": "Libertador",
                "direccion_destino": "Av. Universidad, Edif. Centro, Apto 12",
                "estado_envio": "Entregado",
                "timestamp_salida": ahora - (75 * 60),
                "timestamp_entrega": ahora - (43 * 60),
                "timestamp_retorno": None,
                "eta_minutos": 35.0,
                "tiempo_real_minutos": 32.0,
                "operador_id": "OPE-001",
            },
            {
                "id": "ENV-003",
                "vehiculo_id": "UNT-04",
                "cliente_id": "CLI-002",
                "estado_destino": "Distrito Capital",
                "municipio_destino": "Libertador",
                "direccion_destino": "Av. Universidad, Edif. Centro, Apto 12",
                "estado_envio": "En Camino",
                "timestamp_salida": ahora - (210 * 60),
                "timestamp_entrega": None,
                "timestamp_retorno": None,
                "eta_minutos": 32.0,
                "tiempo_real_minutos": None,
                "operador_id": "OPE-001",
            },
        ],
        "historial_eta": {
            "municipios": {
                "Libertador": {"estado": "Distrito Capital", "tiempos_minutos": [32.0], "promedio_minutos": 32.0}
            },
            "estados": {
                "Distrito Capital": {"tiempos_minutos": [32.0], "promedio_minutos": 32.0}
            },
        },
    }


def cargar_bd() -> dict:
    """Puente de lectura (tus compañeros lo reemplazarán por la llamada a la API/BD)."""
    if "omnitracker_bd" not in st.session_state:
        st.session_state["omnitracker_bd"] = _inicializar_bd_demo()
    return st.session_state["omnitracker_bd"]


def guardar_bd(data: dict) -> bool:
    """Puente de escritura (tus compañeros lo reemplazarán por POST/PUT a la API/BD)."""
    st.session_state["omnitracker_bd"] = data
    return True


# ==============================================================================
# ALGORITMO ETA EN CASCADA (Municipio -> Estado -> Defecto)
# ==============================================================================
def obtener_eta_cascada(estado: str, municipio: str) -> tuple[float, str]:
    data = cargar_bd()
    historial = data.get("historial_eta", {})

    datos_muni = historial.get("municipios", {}).get(municipio)
    if datos_muni and datos_muni.get("promedio_minutos") is not None:
        return datos_muni["promedio_minutos"], f"Historial del Municipio ({municipio})"

    datos_edo = historial.get("estados", {}).get(estado)
    if datos_edo and datos_edo.get("promedio_minutos") is not None:
        return datos_edo["promedio_minutos"], f"Promedio General del Estado ({estado})"

    eta_defecto = float(data.get("config", {}).get("eta_defecto_minutos", 45))
    return eta_defecto, "Valor Estándar por Defecto (Zona Nueva)"


# ==============================================================================
# AUTENTICACIÓN Y REGISTRO DE USUARIOS
# ==============================================================================
def autenticar_usuario(rol: str, user_id: str, contrasena: str, token: str = "") -> tuple[bool, str, dict | None]:
    data = cargar_bd()
    uid = user_id.strip().upper()

    if rol == "Cliente":
        for cli in data["usuarios"]["clientes"]:
            if cli["id"].upper() == uid:
                if cli["contrasena"] == contrasena:
                    return True, f"Bienvenido/a, {cli['nombre']}", {**cli, "rol": "Cliente"}
                return False, "Contraseña incorrecta.", None
        return False, f"No se encontró ningún cliente con el ID '{uid}'.", None

    elif rol == "Operador":
        token_real = data.get("config", {}).get("token_operador", "SKYTRACK2026")
        if token.strip() != token_real:
            return False, "Acceso denegado: Token de seguridad empresarial incorrecto.", None
        for op in data["usuarios"]["operadores"]:
            if op["id"].upper() == uid:
                if op["contrasena"] == contrasena:
                    return True, f"Bienvenido/a, {op['nombre']}", {**op, "rol": "Operador"}
                return False, "Contraseña incorrecta.", None
        return False, f"No se encontró ningún operador con el ID '{uid}'.", None

    return False, "Rol inválido.", None


def registrar_cliente(user_id: str, nombre: str, contrasena: str, estado: str, municipio: str, direccion: str) -> tuple[bool, str]:
    data = cargar_bd()
    uid = user_id.strip().upper()
    if not uid or not nombre.strip() or not contrasena or not direccion.strip():
        return False, "Todos los campos son obligatorios."
    if any(c["id"].upper() == uid for c in data["usuarios"]["clientes"]):
        return False, f"El ID '{uid}' ya está registrado."

    data["usuarios"]["clientes"].append({
        "id": uid,
        "nombre": nombre.strip(),
        "contrasena": contrasena,
        "estado": estado,
        "municipio": municipio,
        "direccion": direccion.strip(),
    })
    guardar_bd(data)
    return True, f"Cliente '{nombre.strip()}' ({uid}) registrado con éxito."


def registrar_operador(user_id: str, nombre: str, contrasena: str, token: str) -> tuple[bool, str]:
    data = cargar_bd()
    token_real = data.get("config", {}).get("token_operador", "SKYTRACK2026")
    if token.strip() != token_real:
        return False, "Token de Seguridad Empresarial inválido."

    uid = user_id.strip().upper()
    if not uid or not nombre.strip() or not contrasena:
        return False, "Todos los campos son obligatorios."
    if any(o["id"].upper() == uid for o in data["usuarios"]["operadores"]):
        return False, f"El ID '{uid}' ya existe."

    data["usuarios"]["operadores"].append({
        "id": uid,
        "nombre": nombre.strip(),
        "contrasena": contrasena,
    })
    guardar_bd(data)
    return True, f"Operador '{nombre.strip()}' ({uid}) registrado con éxito."


# ==============================================================================
# GESTIÓN DE FLOTA (AGREGAR UNIDADES Y EDITAR ESTADOS)
# ==============================================================================
def agregar_vehiculo(vehiculo_id: str, placa: str, tipo: str, modelo: str, estado: str = "Disponible") -> tuple[bool, str]:
    data = cargar_bd()
    vid = vehiculo_id.strip().upper()
    vplaca = placa.strip().upper()
    vmodelo = modelo.strip()

    if not vid or not vplaca or not vmodelo:
        return False, "Completa el ID, la placa/matrícula y el modelo de la unidad."
    if any(v["id"].upper() == vid for v in data["vehiculos"]):
        return False, f"Ya existe una unidad con el ID '{vid}'."
    if any(v.get("placa", "").upper() == vplaca for v in data["vehiculos"]):
        return False, f"Ya existe una unidad registrada con la placa '{vplaca}'."

    data["vehiculos"].append({
        "id": vid,
        "placa": vplaca,
        "tipo": tipo,
        "modelo": vmodelo,
        "estado": estado,
        "envio_activo_id": None,
    })
    guardar_bd(data)
    return True, f"Unidad {vid} ({tipo} • {vmodelo}) agregada correctamente a la flota."


def actualizar_estado_vehiculo(vehiculo_id: str, nuevo_estado: str) -> tuple[bool, str]:
    data = cargar_bd()
    vehiculo = next((v for v in data["vehiculos"] if v["id"].upper() == vehiculo_id.upper()), None)
    if not vehiculo:
        return False, f"No se encontró la unidad '{vehiculo_id}'."

    vehiculo["estado"] = nuevo_estado
    # Si pasa manualmente a Disponible o Mantenimiento, se desvincula el envío activo
    if nuevo_estado in ["Disponible", "Mantenimiento"]:
        vehiculo["envio_activo_id"] = None

    guardar_bd(data)
    return True, f"Estado de {vehiculo_id} actualizado a '{nuevo_estado}'."


# ==============================================================================
# ACCIONES OPERATIVAS (DESPACHO, RETORNO A BASE, EXTRAVÍOS)
# ==============================================================================
def despachar_envio(operador_id: str, cliente_id: str, vehiculo_id: str) -> tuple[bool, str]:
    data = cargar_bd()
    cliente = next((c for c in data["usuarios"]["clientes"] if c["id"].upper() == cliente_id.upper()), None)
    vehiculo = next((v for v in data["vehiculos"] if v["id"].upper() == vehiculo_id.upper()), None)

    if not cliente:
        return False, "Cliente no encontrado."
    if not vehiculo or vehiculo["estado"] != "Disponible":
        return False, "La unidad seleccionada no está disponible."

    nuevo_id = f"ENV-{len(data['envios']) + 1:03d}"
    eta_min, criterio = obtener_eta_cascada(cliente["estado"], cliente["municipio"])

    nuevo_envio = {
        "id": nuevo_id,
        "vehiculo_id": vehiculo["id"],
        "cliente_id": cliente["id"],
        "estado_destino": cliente["estado"],
        "municipio_destino": cliente["municipio"],
        "direccion_destino": cliente["direccion"],
        "estado_envio": "En Camino",
        "timestamp_salida": time.time(),
        "timestamp_entrega": None,
        "timestamp_retorno": None,
        "eta_minutos": eta_min,
        "tiempo_real_minutos": None,
        "operador_id": operador_id,
    }

    vehiculo["estado"] = "En Camino"
    vehiculo["envio_activo_id"] = nuevo_id
    data["envios"].append(nuevo_envio)
    guardar_bd(data)
    return True, f"Envío {nuevo_id} despachado con {vehiculo['id']} ({vehiculo['modelo']}). ETA: {eta_min} min ({criterio})."


def confirmar_retorno_base() -> tuple[int, str]:
    data = cargar_bd()
    retornando = [v for v in data["vehiculos"] if v["estado"] == "Retornando"]
    if not retornando:
        return 0, "No hay unidades retornando a base en este momento."

    envios_dict = {e["id"]: e for e in data["envios"]}
    for v in retornando:
        env_id = v.get("envio_activo_id")
        if env_id and env_id in envios_dict:
            envios_dict[env_id]["timestamp_retorno"] = time.time()
        v["estado"] = "Disponible"
        v["envio_activo_id"] = None

    guardar_bd(data)
    return len(retornando), f"{len(retornando)} unidad(es) recibida(s) en base y marcadas como 'Disponible'."


def verificar_extraviados() -> list[str]:
    data = cargar_bd()
    umbral = data.get("config", {}).get("umbral_extravio_minutos", 180)
    envios_por_id = {e["id"]: e for e in data["envios"]}
    alertas = []

    for v in data["vehiculos"]:
        if v["estado"] in ["En Camino", "Retornando"] and v.get("envio_activo_id"):
            env = envios_por_id.get(v["envio_activo_id"])
            if env and env.get("timestamp_salida"):
                min_volando = (time.time() - env["timestamp_salida"]) / 60
                if min_volando > umbral:
                    v["estado"] = "Extraviado"
                    env["estado_envio"] = "Extraviado"
                    alertas.append(f"Unidad {v['id']} (Envío {env['id']}) marcada como EXTRAVIADA ({min_volando:.1f} min > {umbral} min).")

    if alertas:
        guardar_bd(data)
    return alertas


# ==============================================================================
# ACCIONES DE CLIENTE (CONFIRMAR RECEPCIÓN Y ACTUALIZAR HISTORIAL ETA)
# ==============================================================================
def confirmar_recepcion_cliente(envio_id: str) -> tuple[bool, str]:
    data = cargar_bd()
    envio = next((e for e in data["envios"] if e["id"] == envio_id), None)
    if not envio or envio["estado_envio"] != "En Camino":
        return False, "El envío no se encuentra 'En Camino'."

    ahora = time.time()
    salida = envio.get("timestamp_salida") or ahora
    tiempo_real_min = round(max(0.1, (ahora - salida) / 60), 2)

    envio["timestamp_entrega"] = ahora
    envio["tiempo_real_minutos"] = tiempo_real_min
    envio["estado_envio"] = "Entregado"

    for v in data["vehiculos"]:
        if v["id"] == envio["vehiculo_id"]:
            v["estado"] = "Retornando"
            break

    edo = envio["estado_destino"]
    muni = envio["municipio_destino"]
    hist_muni = data["historial_eta"].setdefault("municipios", {})
    hist_edo = data["historial_eta"].setdefault("estados", {})

    if muni not in hist_muni:
        hist_muni[muni] = {"estado": edo, "tiempos_minutos": [], "promedio_minutos": None}
    hist_muni[muni]["tiempos_minutos"].append(tiempo_real_min)
    hist_muni[muni]["promedio_minutos"] = round(sum(hist_muni[muni]["tiempos_minutos"]) / len(hist_muni[muni]["tiempos_minutos"]), 2)

    if edo not in hist_edo:
        hist_edo[edo] = {"tiempos_minutos": [], "promedio_minutos": None}
    hist_edo[edo]["tiempos_minutos"].append(tiempo_real_min)
    hist_edo[edo]["promedio_minutos"] = round(sum(hist_edo[edo]["tiempos_minutos"]) / len(hist_edo[edo]["tiempos_minutos"]), 2)

    guardar_bd(data)
    return (
        True,
        f"Paquete {envio_id} recibido en {tiempo_real_min} min. "
        f"Nuevo ETA promedio en {muni}: {hist_muni[muni]['promedio_minutos']} min. "
        f"La unidad {envio['vehiculo_id']} ahora está 'Retornando' a base.",
    )