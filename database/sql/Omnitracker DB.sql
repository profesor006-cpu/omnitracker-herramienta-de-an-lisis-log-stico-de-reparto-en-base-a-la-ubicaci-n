--DROP TABLE IF EXISTS envios CASCADE;
--DROP TABLE IF EXISTS usuarios CASCADE;
--DROP TABLE IF EXISTS vehiculos CASCADE;
--DROP TABLE IF EXISTS municipios CASCADE;
--DROP TABLE IF EXISTS estados CASCADE;
--DROP TABLE IF EXISTS paises CASCADE;

CREATE TABLE paises (
	nombre varchar(100) PRIMARY KEY
);

CREATE TABLE estados(
	nombre varchar(100) NOT NULL,
	nombre_pais varchar(100) NOT NULL REFERENCES paises(nombre) ON DELETE CASCADE,
	PRIMARY KEY (nombre_pais,nombre)	
);

CREATE TABLE municipios(
	nombre varchar(100) NOT NULL,
	nombre_pais varchar(100) NOT NULL,
	nombre_estado varchar(100) NOT NULL,
	PRIMARY KEY (nombre_pais,nombre_estado,nombre),
	FOREIGN KEY (nombre_pais,nombre_estado) REFERENCES 
	estados(nombre_pais,nombre) ON DELETE CASCADE
);

CREATE TABLE vehiculos(
	id_vehiculo SERIAL PRIMARY KEY ,
	placa varchar(30) NOT NULL UNIQUE,
	tipo_vehiculo varchar(20) NOT NULL CHECK(tipo_vehiculo IN ('DRON','CAMION','CARRO','MOTO','AVION','BARCO')),
	modelo varchar(30) NOT NULL,
	estadoOperativo varchar(30) NOT NULL
);

CREATE TABLE usuarios(
	id_usuario VARCHAR(30) PRIMARY KEY,
	nombre VARCHAR(120) NOT NULL,
	passwordUSer TEXT NOT NULL,
	rol varchar(20) NOT NULL CHECK ( rol IN ('OPERADOR','CLIENTE')),
	nombre_pais varchar(100) NOT NULL,
	nombre_estado varchar(100) NOT NULL,
	nombre_municipio varchar(100) NOT NULL,
	direccion TEXT NOT NULL,
	FOREIGN KEY (nombre_pais,nombre_estado,nombre_municipio)
	REFERENCES municipios(nombre_pais,nombre_estado,nombre)	
);

CREATE TABLE envios(
	id_envio SERIAL PRIMARY KEY,
	id_cliente VARCHAR(30) NOT NULL REFERENCES usuarios(id_usuario),
	id_vehiculo INTEGER NOT NULL REFERENCES vehiculos(id_vehiculo),
	
	municipio_origen VARCHAR(100) NOT NULL,
	estado_origen VARCHAR(100) NOT NULL,
	pais_origen VARCHAR(100) NOT NULL,
	
	municipio_destino VARCHAR(100) NOT NULL,
	estado_destino VARCHAR(100) NOT NULL,
	pais_destino VARCHAR(100) NOT NULL,
	
	estado_envio varchar(100) NOT NULL CHECK( estado_envio IN ('ENTREGADO','EN CAMINO','EXTRAVIADO')),
	eta_estimado_min numeric(10,2) NOT NULL,
	tiempo_salida timestamp NOT NULL,
	tiempo_entrega timestamp NOT NULL,
	duracion_real_min numeric(10,2),
	distancia NUMERIC (10,2) NOT NULL,
	
	FOREIGN KEY (pais_origen, estado_origen, municipio_origen)
	REFERENCES municipios (nombre_pais,nombre_estado,nombre),
	FOREIGN KEY (pais_destino,estado_destino,municipio_destino)
	REFERENCES municipios (nombre_pais,nombre_estado, nombre)
);

CREATE INDEX IF NOT EXISTS idx_envios_cliente
    ON envios(id_cliente);

CREATE INDEX IF NOT EXISTS idx_envios_vehiculo
    ON envios(id_vehiculo);

CREATE INDEX IF NOT EXISTS idx_envios_destino
    ON envios(pais_destino, estado_destino, municipio_destino);

CREATE INDEX IF NOT EXISTS idx_vehiculos_estado
    ON vehiculos(tipo_vehiculo, estadoOperativo);
	
-- Vista consolidada que une envíos con los datos de su vehículo asignado para facilitar reportes, métricas de desempeño y consultas desde Python/Pandas
CREATE OR REPLACE VIEW vista_envios_analitica AS 
SELECT
    e.id_envio,
    e.id_cliente,
    v.placa AS vehiculo_placa,
    v.tipo_vehiculo,
    v.modelo AS vehiculo_modelo,
    v.estadoOperativo AS vehiculo_estado_operativo,
    e.pais_origen,
    e.estado_origen,
    e.municipio_origen,
    e.pais_destino,
    e.estado_destino,
    e.municipio_destino,
	e.distancia,
    e.estado_envio,
    e.eta_estimado_min,
    e.duracion_real_min,
    e.tiempo_salida,
    e.tiempo_entrega

FROM envios e
JOIN vehiculos v ON e.id_vehiculo = v.id_vehiculo;

GRANT USAGE ON SCHEMA public TO service_role, authenticated;

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO authenticated;

GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO service_role;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO authenticated;

-- Asegurar permisos también para tablas y secuencias que se creen en el futuro
ALTER DEFAULT PRIVILEGES IN SCHEMA public
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO service_role, authenticated;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
GRANT USAGE, SELECT ON SEQUENCES TO service_role, authenticated;

