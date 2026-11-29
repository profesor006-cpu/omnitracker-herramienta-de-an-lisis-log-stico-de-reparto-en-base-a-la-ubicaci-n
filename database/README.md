# Módulo `databaseOT.py` — Base de Datos, Autenticación y Analítica

Módulo central en Python que conecta **Omnitracker** con **Supabase**. Gestiona catálogos geográficos, autenticación segura de usuarios, control de vehículos y envíos (con cálculo histórico automático de ETA y tiempos reales de entrega), y entrega datos listos en **Pandas** para el análisis logístico.

## 1. Configuración rápida

1. Instala las dependencias necesarias:
   ```bash
   pip install supabase pandas python-dotenv
   ```

2. Crea tu archivo `.env` en la carpeta `database/` tomando como base `.env.example`:
   ```env
   SUPABASE_URL=tu_url_de_supabase
   SUPABASE_KEY=tu_clave_de_supabase
   ```
   > **Nota:** No subas tu archivo `.env` al repositorio (ya está excluido en `.gitignore`).

## 2. Catálogo de funciones

*(Todas las funciones de consulta o escritura incluyen el parámetro opcional `client=None`; si no se pasa, se conectan automáticamente).*

> **Helpers internos (`get_client` y `norm`):** `get_client()` abre la conexión con Supabase usando el `.env` y `norm(valor)` limpia espacios y pasa textos a mayúsculas. Ambas se ejecutan automáticamente dentro de las demás funciones del módulo, por lo que normalmente no necesitas llamarlas por separado.

### Geografía

| Función | Parámetros clave | Cuándo usarla | Descripción |
| :--- | :--- | :--- | :--- |
| `validar_ubicacion(...)` | `pais`, `estado`, `municipio` | Al validar la dirección de un cliente o las rutas de origen/destino de un envío. | Verifica si la combinación geográfica existe en `municipios` (`True` / `False`). |
| `listar_paises()` | — | Al poblar selectores o menús iniciales de país. | Retorna la lista ordenada de países disponibles. |
| `listar_estados(...)` | `pais` | Al cargar estados después de elegir un país. | Retorna los estados pertenecientes a un país. |
| `listar_municipios(...)` | `pais`, `estado` | Al cargar municipios tras seleccionar país y estado. | Retorna los municipios de un estado y país específicos. |

### Usuarios y seguridad

| Función | Parámetros clave | Cuándo usarla | Descripción |
| :--- | :--- | :--- | :--- |
| `crear_usuario(...)` | `id_usuario`, `nombre`, `password`, `rol`, `pais=None`, `estado=None`, `municipio=None`, `direccion=None` | Al registrar nuevos usuarios (`OPERADOR` o `CLIENTE`) desde un menú o formulario. | Hashea la contraseña, valida ubicación si es cliente y guarda el registro en `usuarios`. |
| `iniciar_sesion(...)` | `id_usuario`, `password_ingresada` | Al autenticar el acceso de un usuario al sistema o menú. | Valida credenciales y retorna el diccionario del usuario o `None` si falla. |
| `obtener_usuario(...)` | `id_usuario` | Para consultar el perfil de un usuario o comprobar si ya existe un ID. | Busca un usuario por su identificador o retorna `None`. |
| `hashear_password(...)` | `password_plana` | Solo si necesitas generar un hash manual fuera de `crear_usuario`. | Genera un hash seguro (**PBKDF2-HMAC-SHA256**, 100,000 rondas) con sal aleatoria. |
| `verificar_password(...)` | `password_plana`, `password_guardada` | Solo si verificas contraseñas manualmente contra un hash ya consultado. | Comprueba si una contraseña coincide con el hash almacenado. |

### Vehículos

| Función | Parámetros clave | Cuándo usarla | Descripción |
| :--- | :--- | :--- | :--- |
| `crear_vehiculo(...)` | `placa`, `tipo_vehiculo`, `modelo`, `estado_operativo="DISPONIBLE"` | Al dar de alta una nueva unidad en la flota. | Registra el vehículo con campos normalizados en `vehiculos`. |
| `listar_vehiculos(...)` | `estado_operativo=None`, `tipo_vehiculo=None` | Al mostrar la flota disponible para asignar un envío o filtrar unidades. | Lista vehículos con filtros opcionales por estado operativo o tipo. |
| `obtener_vehiculo_por_placa(...)` | `placa` | Antes de crear un vehículo o al buscarlo por matrícula. | Busca un vehículo específico por su placa o retorna `None`. |
| `actualizar_estado_vehiculo(...)` | `id_vehiculo`, `nuevo_estado` | Cuando una unidad pasa a ruta, mantenimiento o vuelve a estar disponible. | Cambia `estadooperativo` de un vehículo existente. |

### Envíos, cálculo de ETA y formato de tiempos

| Función | Parámetros clave | Cuándo usarla | Descripción |
| :--- | :--- | :--- | :--- |
| `calcular_eta_politica(...)` | `id_vehiculo`, `pais_origen`, `estado_origen`, `municipio_origen`, `pais_destino`, `estado_destino`, `municipio_destino`, `eta_defecto_min=120.0` | Para previsualizar o calcular el ETA estimado en minutos antes de despachar un envío. | Promedia `duracion_real_min` de envíos `ENTREGADO` con el mismo `tipo_vehiculo` siguiendo la cascada **municipio destino → estado destino → país destino**; si no hay historial, retorna `eta_defecto_min`. |
| `crear_envio(...)` | `id_cliente`, `id_vehiculo`, `pais_origen`, `estado_origen`, `municipio_origen`, `pais_destino`, `estado_destino`, `municipio_destino`, `distancia`, `eta_estimado_min`, `tiempo_salida`, `tiempo_entrega`, `estado_envio="EN CAMINO"`, `duracion_real_min=None` | Al despachar o registrar un nuevo envío validando cliente, vehículo y rutas. | Valida entidades y ubicaciones, **anula `eta_estimado_min` recibido** y asigna automáticamente el promedio calculado por `calcular_eta_politica`. |
| `listar_envios(...)` | `estado_envio=None`, `id_cliente=None` | Para consultar el historial o estado de envíos en menús, tablas o vistas. | Lista envíos del más reciente al más antiguo con filtros opcionales. |
| `actualizar_estado_envio(...)` | `id_envio`, `nuevo_estado`, `duracion_real_min=None`, `tiempo_entrega=None` | Al cambiar el estado de un envío (por ejemplo, a `ENTREGADO` o cancelado). | Al marcar `ENTREGADO` sin `tiempo_entrega` manual, toma la hora actual del sistema, registra `tiempo_entrega` y calcula `duracion_real_min` contra `tiempo_salida` para futuros promedios. |
| `minutos_a_dhms(...)` | `minutos` | Al convertir una duración numérica en minutos a un formato legible para el usuario. | Devuelve un diccionario con `dias`, `horas`, `minutos`, `segundos` y el texto formateado (ej. `0d 02h 00m 00s`), o `None` si es nulo. |
| `formatear_envio_para_vista(...)` | `envio` | Antes de imprimir o mostrar un envío en menús o interfaces sin alterar su valor numérico en BD. | Retorna una copia del envío agregando la clave `eta_dhms` en formato `Xd YYh ZZm WWs` (o `"N/A"`). |

### Analítica con Pandas

| Función | Parámetros clave | Cuándo usarla | Descripción |
| :--- | :--- | :--- | :--- |
| `obtener_envios_df()` | — | Al generar métricas, KPIs o gráficos en Pandas / Streamlit / scripts analíticos. | Consulta `vista_envios_analitica`, formatea tipos y agrega `min_por_km` y `desvio_eta_min`. |

### Mantenimiento

| Función | Parámetros clave | Cuándo usarla | Descripción |
| :--- | :--- | :--- | :--- |
| `limpiar_base_datos(...)` | `incluir_catalogos=False` | Durante pruebas o reseteos cuando necesites vaciar registros antes de volver a cargar. | Vacía `envios`, `vehiculos` y `usuarios` en orden seguro (y los catálogos geográficos si `incluir_catalogos=True`). |

## 3. Ejemplos de integración

### Inicio de sesión (menú o interfaz)
```python
from database import databaseOT as db

usuario = db.iniciar_sesion("OP-001", "clave123")
if usuario:
    print(f"Bienvenido {usuario['nombre']} ({usuario['rol']})")
else:
    print("Credenciales inválidas")
```

### Despacho, visualización de ETA y entrega automática
```python
from datetime import datetime
from database import databaseOT as db

# 1. Crear envío (eta_estimado_min se calcula automáticamente según historial del tipo_vehiculo)
envio = db.crear_envio(
    id_cliente="CLI-001",
    id_vehiculo=1,
    pais_origen="VENEZUELA",
    estado_origen="DISTRITO CAPITAL",
    municipio_origen="LIBERTADOR",
    pais_destino="VENEZUELA",
    estado_destino="MIRANDA",
    municipio_destino="CHACAO",
    distancia=10.5,
    eta_estimado_min=0,
    tiempo_salida=datetime.now(),
    tiempo_entrega=None,
)

# 2. Formatear para mostrar en interfaz (mantiene eta_estimado_min numérico en BD)
envio_vista = db.formatear_envio_para_vista(envio)
print(f"Envío #{envio_vista['id_envio']} - ETA: {envio_vista['eta_dhms']}")

# 3. Marcar como entregado (toma la hora actual y calcula duracion_real_min solo)
envio_entregado = db.actualizar_estado_envio(envio["id_envio"], "ENTREGADO")
print(f"Duración real: {envio_entregado['duracion_real_min']} min")
```

### Carga de datos para analítica y gráficos (Streamlit / ETL)
```python
from database import databaseOT as db

df = db.obtener_envios_df()
if not df.empty:
    print(df[["id_envio", "distancia", "min_por_km", "desvio_eta_min"]].head())
```