from pathlib import Path
import shutil
import kagglehub

ARCHIVOS_OLIST = [
    "olist_orders_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_sellers_dataset.csv",
    "olist_geolocation_dataset.csv",
]

ARCHIVOS_DATACO = [
    "DataCoSupplyChainDataset.csv",
]


def _descargar_y_copiar(slug_kaggle: str, archivos_esperados: list[str], carpeta_destino: Path):
    """Descarga un dataset público de Kaggle y copia solo los CSV necesarios a data/."""
    faltantes = [f for f in archivos_esperados if not (carpeta_destino / f).exists()]
    if not faltantes:
        return

    ruta_cache = Path(kagglehub.dataset_download(slug_kaggle))
    for nombre in faltantes:
        coincidencias = list(ruta_cache.rglob(nombre))
        if coincidencias:
            shutil.copy2(coincidencias[0], carpeta_destino / nombre)


def asegurar_datasets(ruta_data: str = "data") -> tuple[bool, str]:
    """Verifica que los CSV de Olist y DataCo existan en data/; si faltan, los descarga."""
    destino = Path(ruta_data)
    destino.mkdir(parents=True, exist_ok=True)

    todos = ARCHIVOS_OLIST + ARCHIVOS_DATACO
    if all((destino / f).exists() for f in todos):
        return True, "Datasets locales listos."

    try:
        _descargar_y_copiar("olistbr/brazilian-ecommerce", ARCHIVOS_OLIST, destino)
        _descargar_y_copiar(
            "shashwatwork/dataco-smart-supply-chain-for-big-data-analysis",
            ARCHIVOS_DATACO,
            destino,
        )
        return True, "Datasets descargados correctamente en data/."
    except Exception as e:
        return False, f"No se pudieron descargar automáticamente los CSV: {e}"


if __name__ == "__main__":
    ok, msg = asegurar_datasets()
    print(msg)