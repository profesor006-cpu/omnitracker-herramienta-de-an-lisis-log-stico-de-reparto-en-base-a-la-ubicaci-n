import random
from datetime import datetime, timedelta
from databaseOT import crear_envio, listar_estados, listar_municipios, listar_vehiculos


def generar_envios_vzla(cantidad=10, id_cliente="CLI-001", id_vehiculo=None, guardar=False):
    # Cargo estados y municipios de Venezuela desde la BD
    estados = listar_estados("VENEZUELA")
    rutas = {}
    for est in estados:
        mun = listar_municipios("VENEZUELA", est)
        if mun:
            rutas[est] = mun

    if not rutas:
        return []

    if id_vehiculo is None:
        vehiculos = listar_vehiculos()
        if not vehiculos:
            return []
        id_vehiculo = vehiculos[0]["id_vehiculo"]

    envios = []
    ahora = datetime.now()
    lista_estados = list(rutas.keys())

    for _ in range(cantidad):
        est_orig = random.choice(lista_estados)
        mun_orig = random.choice(rutas[est_orig])
        est_dest = random.choice(lista_estados)
        mun_dest = random.choice(rutas[est_dest])

        distancia = round(random.uniform(3.0, 150.0), 2)
        eta_estimado = round(random.uniform(15.0, 180.0), 2)
        tiempo_salida = ahora - timedelta(hours=random.randint(1, 48))

        # Dejo algunos envíos ya entregados y otros en camino
        if random.choice([True, False]):
            duracion_real = round(max(5.0, eta_estimado + random.uniform(-15.0, 25.0)), 2)
            tiempo_entrega = tiempo_salida + timedelta(minutes=duracion_real)
            estado_envio = "ENTREGADO"
        else:
            duracion_real = None
            tiempo_entrega = None
            estado_envio = "EN CAMINO"

        envio = {
            "id_cliente": id_cliente,
            "id_vehiculo": id_vehiculo,
            "pais_origen": "VENEZUELA",
            "estado_origen": est_orig,
            "municipio_origen": mun_orig,
            "pais_destino": "VENEZUELA",
            "estado_destino": est_dest,
            "municipio_destino": mun_dest,
            "distancia": distancia,
            "eta_estimado_min": eta_estimado,
            "tiempo_salida": tiempo_salida.isoformat(),
            "tiempo_entrega": tiempo_entrega.isoformat() if tiempo_entrega else None,
            "estado_envio": estado_envio,
            "duracion_real_min": duracion_real,
        }

        if guardar:
            datos = crear_envio(
                id_cliente=id_cliente,
                id_vehiculo=id_vehiculo,
                pais_origen="VENEZUELA",
                estado_origen=est_orig,
                municipio_origen=mun_orig,
                pais_destino="VENEZUELA",
                estado_destino=est_dest,
                municipio_destino=mun_dest,
                distancia=distancia,
                eta_estimado_min=eta_estimado,
                tiempo_salida=tiempo_salida,
                tiempo_entrega=tiempo_entrega,
                estado_envio=estado_envio,
                duracion_real_min=duracion_real,
            )
            envios.append(datos)
        else:
            envios.append(envio)

    return envios


if __name__ == "__main__":
    resultado = generar_envios_vzla(cantidad=5, guardar=False)
    for envio in resultado:
        print(envio)