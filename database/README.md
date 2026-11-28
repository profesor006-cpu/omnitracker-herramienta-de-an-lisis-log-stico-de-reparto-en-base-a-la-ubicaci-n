# Módulo `databaseOT.py` — Base de Datos, Autenticación y Analítica

Módulo central en Python que conecta **Omnitracker** con **Supabase**. Gestiona catálogos geográficos, autenticación segura de usuarios, control de vehículos y envíos, y entrega datos listos en **Pandas** para el análisis logístico.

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

*(Todas las funciones incluyen el parámetro opcional `client=None`; si no se pasa, se conectan automáticamente).*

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

### Envíos

| Función | Parámetros clave | Cuándo usarla | Descripción |
| :--- | :--- | :--- | :--- |
| `crear_envio(...)` | `id_cliente`, `id_vehiculo`, `pais_origen`, `estado_origen`, `municipio_origen`, `pais_destino`, `estado_destino`, `municipio_destino`, `distancia`, `eta_estimado_min`, `tiempo_salida`, `tiempo_entrega`, `estado_envio="EN CAMINO"`, `duracion_real_min=None` | Al despachar o registrar un nuevo envío validando cliente, vehículo y rutas. | Valida las referencias y ubicaciones antes de insertar en `envios`. |
| `listar_envios(...)` | `estado_envio=None`, `id_cliente=None` | Para consultar el historial o estado de envíos en menús, tablas o vistas. | Lista envíos del más reciente al más antiguo con filtros opcionales. |
| `actualizar_estado_envio(...)` | `id_envio`, `nuevo_estado`, `duracion_real_min=None`, `tiempo_entrega=None` | Al cambiar el estado de un envío (por ejemplo, a `ENTREGADO` o cancelado). | Actualiza el estado y, al entregar sin duración manual, calcula `duracion_real_min` desde `tiempo_salida`. |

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

### Carga de datos para analítica y gráficos (Streamlit / ETL)
```python
from database import databaseOT as db

df = db.obtener_envios_df()
if not df.empty:
    print(df[["id_envio", "distancia", "min_por_km", "desvio_eta_min"]].head())
```