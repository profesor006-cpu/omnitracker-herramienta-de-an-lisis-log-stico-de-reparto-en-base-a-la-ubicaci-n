import json
import random
from modelos import Envio

with open("basesD.json", "r", encoding="utf-8") as archivo:
    datos = json.load(archivo)

ubicaciones = datos["ubicaciones_validas"]
estados = list(ubicaciones.keys())
fechas_prueba = ["2026-10-01", "2026-10-05", "2026-10-12", "2026-10-18", "2026-10-25"]

envios_simulados = []

for i in range(5):
    estado = random.choice(estados)
    municipio = random.choice(ubicaciones[estado])
    distancia = round(random.uniform(2.5, 22.0), 1)
    fecha_compra = fechas_prueba[i]

    envio = Envio(
        id_envio=f"ENV-SIM-{i + 1:03d}",
        dron_id="DRN-001",
        cliente_id="CLI-001",
        estado_destino=estado,
        municipio_destino=municipio,
        direccion_destino=f"Dirección simulada en {municipio}",
        operador_id="OPE-001",
        eta_minutos=45,
        fecha_compra=fecha_compra,
        distancia=distancia,
    )
    envios_simulados.append(envio)

print("Cantidad generada:", len(envios_simulados))
print("Ejemplo:", envios_simulados[0].a_dict())
envios_diccionarios = [e.a_dict() for e in envios_simulados]

with open("envios_simulados.json", "w", encoding="utf-8") as salida:
    json.dump(envios_diccionarios, salida, ensure_ascii=False, indent=4)

print("Guardados en envios_simulados.json")