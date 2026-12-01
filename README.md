# 🚚 Omnitracker — Análisis Geográfico y Logístico de Reparto

Herramienta analítica e interactiva desarrollada en Python para evaluar el desempeño logístico en la recepción, preparación y envío de mercancías en función de su ubicación geográfica.

---

## 👥 Equipo — Grupo Sharkode

* ⚙️ **Carlos Hidalgo** — Pipeline ETL, limpieza y unificación de datos.
* 🗄️ **Cesar Mendez** — Arquitectura de datos y almacenamiento.
* 🚁 **Gabriel León** — Modelado y simulación de datos SkyTrack.
* 📊 **Gabriel Heredia** — Cálculo de métricas logísticas y análisis geográfico.
* 🖥️ **Anthony Prado** — Interfaz gráfica, mapas y visualización en Streamlit.

---

## 🎯 Problemática y Enfoque

Muchas operaciones logísticas desconocen dónde se concentran sus cuellos de botella operativos, qué zonas presentan mayor tasa de incumplimiento y cómo varía el rendimiento según la ubicación geográfica o la franja horaria.

**Omnitracker** centraliza datos históricos y simulados para responder **7 indicadores clave**:

1. **Zonas de alta demanda:** Regiones/ciudades con mayor volumen de envíos.
2. **Zonas desatendidas:** Regiones con menor cobertura o sin actividad de reparto.
3. **Eficiencia espacial:** Zonas con mayor ratio **tiempo / distancia**.
4. **Patrones temporales:** Horarios y días de la semana con mayor flujo de pedidos.
5. **Tasa de retrasos:** Porcentaje de envíos entregados después de la fecha prometida y zonas más afectadas.
6. **Desglose de tiempos:** Comparativa entre el tiempo de preparación (`compra → transportista`) y el tiempo de tránsito (`transportista → cliente`).
7. **Precisión de estimación (ETA):** Desviación entre el tiempo de entrega prometido y el tiempo real.

---

## 📊 Fuentes de Datos (Datasets)

El sistema unifica y normaliza registros provenientes de tres fuentes:
* **Brazilian E-Commerce Public Dataset (Olist):** Histórico real de órdenes, tiempos de despacho y geolocalización en Brasil.
* **DataCo Smart Supply Chain:** Datos globales de cadena de suministro, tiempos programados vs. reales y estados de entrega.
* **SkyTrack (Datos Propios):** Simulación de logística de última milla con drones en Venezuela (Distrito Capital, Miranda y La Guaira).

---

## 🛠️ Tecnologías Utilizadas

* **Lenguaje:** Python 3.10+
* **Procesamiento y Análisis de Datos:** Pandas, NumPy
* **Interfaz Interactiva:** Streamlit
* **Visualización y Gráficas:** Plotly, Matplotlib
* **Mapas y Geolocalización:** Folium, Streamlit-Folium
* **Almacenamiento y Base de Datos:** PostgreSQL / Supabase
* **Control de Versiones:** Git & GitHub

---

## 📁 Estructura del Proyecto

```text
omnitracker/
├── .streamlit/             # Configuración visual de Streamlit
├── data/                   # CSVs locales (ignorados en Git) y basesD.json
├── database/               # Esquema, conexión y consultas de la BD
│   ├── __init__.py
│   └── db_manager.py       # Funciones para guardar y leer datos
├── src/                    # Lógica principal y procesamiento
│   ├── __init__.py
│   ├── etl_limpieza.py     # Limpieza y unificación (Olist, DataCo, SkyTrack)
│   ├── motor_metricas.py   # Cálculo de los 7 indicadores logísticos
│   ├── data_provider.py    # Conector entre ETL/BD y la interfaz
│   ├── charts.py           # Gráficas de métricas y tiempos
│   └── maps.py             # Mapas geográficos y ratios espaciales
├── skytrack/               # Simulación logística propia
│   ├── __init__.py
│   ├── modelos.py          # Clases Usuario, Dron y Envío
│   └── simular_envios.py   # Generador de histórico sintético
├── app.py                  # Punto de entrada principal (Dashboard)
├── requirements.txt        # Dependencias del proyecto
├── .gitignore              # Archivos y datos pesados ignorados por Git
└── README.md               # Documentación general
```
---

## 🚀 Instalación y Ejecución Local

1. **Clonar el repositorio:**
   ```bash
   git clone [https://github.com/profesor006-cpu/omnitracker-herramienta-de-an-lisis-log-stico-de-reparto-en-base-a-la-ubicaci-n.git](https://github.com/profesor006-cpu/omnitracker-herramienta-de-an-lisis-log-stico-de-reparto-en-base-a-la-ubicaci-n.git)
   cd omnitracker-herramienta-de-an-lisis-log-stico-de-reparto-en-base-a-la-ubicaci-n
2. ## Instalación y ejecución
   1. Instalar dependencias:
   `pip install -r requirements.txt`
   2. Crear el archivo `.env` en la raíz con `SUPABASE_URL` y `SUPABASE_KEY`.
   3. Ejecutar la aplicación:
   `python -m streamlit run app.py`
   *(Al iniciar por primera vez, la app descargará automáticamente los CSV de Olist y DataCo dentro de `data/`).*
