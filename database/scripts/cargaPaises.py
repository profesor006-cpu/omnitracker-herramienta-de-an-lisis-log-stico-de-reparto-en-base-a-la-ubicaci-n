import os
import unicodedata
import requests
from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Faltan SUPABASE_URL o SUPABASE_KEY en el archivo .env")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Códigos ISO2 de los demás países de América (excluyendo VE) + Corea del Sur (KR)
PAISES_OBJETIVO = {
    "AG": "ANTIGUA Y BARBUDA",
    "AR": "ARGENTINA",
    "BS": "BAHAMAS",
    "BB": "BARBADOS",
    "BZ": "BELICE",
    "BO": "BOLIVIA",
    "BR": "BRASIL",
    "CA": "CANADA",
    "CL": "CHILE",
    "CO": "COLOMBIA",
    "CR": "COSTA RICA",
    "CU": "CUBA",
    "DM": "DOMINICA",
    "EC": "ECUADOR",
    "SV": "EL SALVADOR",
    "US": "ESTADOS UNIDOS",
    "GD": "GRANADA",
    "GT": "GUATEMALA",
    "GY": "GUYANA",
    "HT": "HAITI",
    "HN": "HONDURAS",
    "JM": "JAMAICA",
    "MX": "MEXICO",
    "NI": "NICARAGUA",
    "PA": "PANAMA",
    "PY": "PARAGUAY",
    "PE": "PERU",
    "DO": "REPUBLICA DOMINICANA",
    "KN": "SAN CRISTOBAL Y NIEVES",
    "VC": "SAN VICENTE Y LAS GRANADINAS",
    "LC": "SANTA LUCIA",
    "SR": "SURINAM",
    "TT": "TRINIDAD Y TOBAGO",
    "UY": "URUGUAY",
    # "VE" ya fue cargado mediante SQL con sus 335 municipios oficiales
    "KR": "COREA DEL SUR",
}

DATASET_URL = (
    "https://raw.githubusercontent.com/dr5hn/"
    "countries-states-cities-database/master/json/countries%2Bstates%2Bcities.json"
)


def normalizar(texto: str) -> str:
    """Convierte a mayúsculas, elimina tildes/diacríticos y limpia espacios."""
    if not texto:
        return ""
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )
    return " ".join(sin_tildes.upper().split())[:100]


def insertar_por_lotes(tabla: str, registros: list[dict], conflicto: str, tamano_lote: int = 500):
    total = len(registros)
    for i in range(0, total, tamano_lote):
        lote = registros[i : i + tamano_lote]
        supabase.table(tabla).upsert(lote, on_conflict=conflicto).execute()
        print(f"  -> {tabla}: {min(i + tamano_lote, total)}/{total}")


def cargar_geografia():
    print("Descargando catálogo geográfico...")
    resp = requests.get(DATASET_URL, timeout=60)
    resp.raise_for_status()
    data = resp.json()

    paises_rows = []
    estados_rows = {}
    municipios_rows = {}

    for pais in data:
        iso2 = pais.get("iso2")
        if iso2 not in PAISES_OBJETIVO:
            continue

        nombre_pais = PAISES_OBJETIVO[iso2]
        paises_rows.append({"nombre": nombre_pais})

        for estado in pais.get("states", []):
            nombre_estado = normalizar(estado.get("name", ""))
            if not nombre_estado:
                continue

            estados_rows[(nombre_pais, nombre_estado)] = {
                "nombre": nombre_estado,
                "nombre_pais": nombre_pais,
            }

            ciudades = estado.get("cities", [])
            if not ciudades:
                municipios_rows[(nombre_pais, nombre_estado, nombre_estado)] = {
                    "nombre": nombre_estado,
                    "nombre_pais": nombre_pais,
                    "nombre_estado": nombre_estado,
                }
            else:
                for ciudad in ciudades:
                    nombre_muni = normalizar(ciudad.get("name", ""))
                    if not nombre_muni:
                        continue
                    municipios_rows[(nombre_pais, nombre_estado, nombre_muni)] = {
                        "nombre": nombre_muni,
                        "nombre_pais": nombre_pais,
                        "nombre_estado": nombre_estado,
                    }

    print(f"Insertando {len(paises_rows)} países...")
    insertar_por_lotes("paises", paises_rows, "nombre")

    lista_estados = list(estados_rows.values())
    print(f"Insertando {len(lista_estados)} estados/divisiones...")
    insertar_por_lotes("estados", lista_estados, "nombre_pais,nombre")

    lista_municipios = list(municipios_rows.values())
    print(f"Insertando {len(lista_municipios)} municipios/ciudades...")
    insertar_por_lotes("municipios", lista_municipios, "nombre_pais,nombre_estado,nombre")

    print("Catálogo geográfico cargado con éxito.")


if __name__ == "__main__":
    cargar_geografia()