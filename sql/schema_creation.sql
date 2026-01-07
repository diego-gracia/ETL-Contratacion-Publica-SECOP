-- =========================
-- CREACIÓN DE TABLAS
-- =========================

-- =========================
-- TABLA: TIPO_ENTIDAD
-- =========================
CREATE TABLE IF NOT EXISTS tipo_entidad (
  id_tipo_entidad  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nivel_entidad    VARCHAR(255) NOT NULL
);

ALTER TABLE tipo_entidad
  ADD CONSTRAINT uq_tipo_entidad_nivel UNIQUE (nivel_entidad);


-- =========================
-- TABLA: LOCACION
-- =========================
CREATE TABLE IF NOT EXISTS locacion (
  id_locacion   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  departamento  VARCHAR(255) NOT NULL,
  municipio     VARCHAR(255) NOT NULL
);

ALTER TABLE locacion
  ADD CONSTRAINT uq_locacion_dep_mun UNIQUE (departamento, municipio);


-- =========================
-- TABLA: ESTADOS
-- =========================
CREATE TABLE IF NOT EXISTS estados (
  id_estado  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  estado     VARCHAR(255) NOT NULL
);

ALTER TABLE estados
  ADD CONSTRAINT uq_estados_estado UNIQUE (estado);


-- =========================
-- TABLA: MODALIDAD_CONTRATACION
-- =========================
CREATE TABLE IF NOT EXISTS modalidad_contratacion (
  id_modalidad    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tipo_modalidad  VARCHAR(255) NOT NULL
);

ALTER TABLE modalidad_contratacion
  ADD CONSTRAINT uq_modalidad_tipo UNIQUE (tipo_modalidad);


-- =========================
-- TABLA: TIPOS_CONTRATOS
-- =========================
CREATE TABLE IF NOT EXISTS tipos_contratos (
  id_tipo_contrato  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tipo_contrato     VARCHAR(255) NOT NULL
);

ALTER TABLE tipos_contratos
  ADD CONSTRAINT uq_tipos_contratos_tipo UNIQUE (tipo_contrato);


-- =========================
-- TABLA: ORIGENES
-- =========================
CREATE TABLE IF NOT EXISTS origenes (
  id_origen  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  origen     VARCHAR(255) NOT NULL
);

ALTER TABLE origenes
  ADD CONSTRAINT uq_origenes_origen UNIQUE (origen);


-- =========================
-- TABLA: PROVEEDOR
-- =========================
CREATE TABLE IF NOT EXISTS proveedor (
  id_proveedor                    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tipo_documento_proveedor        VARCHAR(255) NOT NULL,
  documento_proveedor             VARCHAR(255) NOT NULL,
  nombre_razon_social_proveedor   VARCHAR(500) NOT NULL
);

ALTER TABLE proveedor
  ADD CONSTRAINT uq_proveedor_doc UNIQUE (tipo_documento_proveedor, documento_proveedor);


-- =========================
-- TABLA: ENTIDAD
-- =========================
CREATE TABLE IF NOT EXISTS entidad (
  id_entidad        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_tipo_entidad   BIGINT NOT NULL,
  codigo_entidad    VARCHAR(255) NOT NULL,
  nombre_entidad    VARCHAR(500),
  nit_entidad       VARCHAR(255),
  id_locacion       BIGINT
);

ALTER TABLE entidad
  ADD CONSTRAINT fk_entidad_tipo
  FOREIGN KEY (id_tipo_entidad) REFERENCES tipo_entidad (id_tipo_entidad)
  ON UPDATE CASCADE ON DELETE RESTRICT;

ALTER TABLE entidad
  ADD CONSTRAINT fk_entidad_locacion
  FOREIGN KEY (id_locacion) REFERENCES locacion (id_locacion)
  ON UPDATE CASCADE ON DELETE SET NULL;

ALTER TABLE entidad
  ADD CONSTRAINT uq_entidad_codigo UNIQUE (codigo_entidad);


-- =========================
-- TABLA: CONTRATOS
-- =========================
CREATE TABLE IF NOT EXISTS contratos (
  id_contrato             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

  id_entidad              BIGINT NOT NULL,
  id_modalidad            BIGINT,
  id_estado               BIGINT,

  objeto_contrato         TEXT,
  objeto_proceso          TEXT,

  id_tipo_contrato        BIGINT,

  fecha_firma             TIMESTAMPTZ,
  fecha_inicio_ejecucion  TIMESTAMPTZ,
  fecha_fin_ejecucion     TIMESTAMPTZ,

  numero_contrato         VARCHAR(255) NOT NULL,
  numero_proceso          VARCHAR(255),

  valor_contrato          NUMERIC(20,0),
  url_contrato            TEXT,

  id_origen               BIGINT,
  id_proveedor            BIGINT,
  
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE contratos
  ADD CONSTRAINT fk_contratos_entidad
  FOREIGN KEY (id_entidad) REFERENCES entidad (id_entidad)
  ON UPDATE CASCADE ON DELETE RESTRICT;

ALTER TABLE contratos
  ADD CONSTRAINT fk_contratos_modalidad
  FOREIGN KEY (id_modalidad) REFERENCES modalidad_contratacion (id_modalidad)
  ON UPDATE CASCADE ON DELETE SET NULL;

ALTER TABLE contratos
  ADD CONSTRAINT fk_contratos_estado
  FOREIGN KEY (id_estado) REFERENCES estados (id_estado)
  ON UPDATE CASCADE ON DELETE SET NULL;

ALTER TABLE contratos
  ADD CONSTRAINT fk_contratos_tipo_contrato
  FOREIGN KEY (id_tipo_contrato) REFERENCES tipos_contratos (id_tipo_contrato)
  ON UPDATE CASCADE ON DELETE SET NULL;

ALTER TABLE contratos
  ADD CONSTRAINT fk_contratos_origen
  FOREIGN KEY (id_origen) REFERENCES origenes (id_origen)
  ON UPDATE CASCADE ON DELETE SET NULL;

ALTER TABLE contratos
  ADD CONSTRAINT fk_contratos_proveedor
  FOREIGN KEY (id_proveedor) REFERENCES proveedor (id_proveedor)
  ON UPDATE CASCADE ON DELETE SET NULL;


-- =========================
-- ÍNDICES PARA RELACIONES
-- =========================
CREATE INDEX IF NOT EXISTS ix_entidad_id_locacion ON entidad (id_locacion);
CREATE INDEX IF NOT EXISTS ix_entidad_id_tipo ON entidad (id_tipo_entidad);

CREATE INDEX IF NOT EXISTS ix_contratos_id_entidad ON contratos (id_entidad);
CREATE INDEX IF NOT EXISTS ix_contratos_id_proveedor ON contratos (id_proveedor);
CREATE INDEX IF NOT EXISTS ix_contratos_numero_proceso ON contratos (numero_proceso);
CREATE INDEX IF NOT EXISTS ix_contratos_fechas ON contratos (fecha_firma, fecha_inicio_ejecucion, fecha_fin_ejecucion);

-- =========================
-- TABLA: CONTRATOS_ULTIMA_VERSION
-- =========================
CREATE TABLE IF NOT EXISTS contratos_ultima_version (
  id_contrato             BIGINT PRIMARY KEY,
  id_entidad              BIGINT NOT NULL,
  id_modalidad            BIGINT,
  id_estado               BIGINT,
  objeto_contrato         TEXT,
  objeto_proceso          TEXT,
  id_tipo_contrato        BIGINT,
  fecha_firma             TIMESTAMPTZ,
  fecha_inicio_ejecucion  TIMESTAMPTZ,
  fecha_fin_ejecucion     TIMESTAMPTZ,
  numero_contrato         VARCHAR(255) NOT NULL,
  numero_proceso          VARCHAR(255),
  valor_contrato          NUMERIC(20,0),
  url_contrato            TEXT,
  id_origen               BIGINT,
  id_proveedor            BIGINT,
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE contratos_ultima_version
  ADD CONSTRAINT fk_contratos_ult_entidad
  FOREIGN KEY (id_entidad) REFERENCES entidad (id_entidad)
  ON UPDATE CASCADE ON DELETE RESTRICT;

ALTER TABLE contratos_ultima_version
  ADD CONSTRAINT fk_contratos_ult_modalidad
  FOREIGN KEY (id_modalidad) REFERENCES modalidad_contratacion (id_modalidad)
  ON UPDATE CASCADE ON DELETE SET NULL;

ALTER TABLE contratos_ultima_version
  ADD CONSTRAINT fk_contratos_ult_estado
  FOREIGN KEY (id_estado) REFERENCES estados (id_estado)
  ON UPDATE CASCADE ON DELETE SET NULL;

ALTER TABLE contratos_ultima_version
  ADD CONSTRAINT fk_contratos_ult_tipo_contrato
  FOREIGN KEY (id_tipo_contrato) REFERENCES tipos_contratos (id_tipo_contrato)
  ON UPDATE CASCADE ON DELETE SET NULL;

ALTER TABLE contratos_ultima_version
  ADD CONSTRAINT fk_contratos_ult_origen
  FOREIGN KEY (id_origen) REFERENCES origenes (id_origen)
  ON UPDATE CASCADE ON DELETE SET NULL;

ALTER TABLE contratos_ultima_version
  ADD CONSTRAINT fk_contratos_ult_proveedor
  FOREIGN KEY (id_proveedor) REFERENCES proveedor (id_proveedor)
  ON UPDATE CASCADE ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS ix_contratos_ult_numero_contrato ON contratos_ultima_version (numero_contrato);
CREATE INDEX IF NOT EXISTS ix_contratos_ult_numero_proceso ON contratos_ultima_version (numero_proceso);

-- =========================
-- ÍNDICE PARA SINCRONIZACIÓN
-- =========================
CREATE INDEX IF NOT EXISTS ix_contratos_created_at_desc ON contratos (created_at DESC);


-- =========================
-- TABLA: SYNC_METADATA
-- =========================
CREATE TABLE IF NOT EXISTS sync_metadata (
  id                  SERIAL PRIMARY KEY,
  tabla_name          VARCHAR(255) UNIQUE NOT NULL,
  last_created_at     TIMESTAMPTZ,
  last_sync_at        TIMESTAMPTZ DEFAULT NOW(),
  registros_procesados INT DEFAULT 0,
  created_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_sync_tabla_name ON sync_metadata (tabla_name);
CREATE INDEX IF NOT EXISTS ix_sync_fecha ON sync_metadata (last_sync_at DESC);


-- =========================
-- TABLA: DATA_QUALITY_CHECKS
-- =========================
CREATE TABLE IF NOT EXISTS data_quality_checks (
  id_check            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_sync             INT,
  tabla_origen        VARCHAR(255) NOT NULL,
  tipo_control        VARCHAR(100) NOT NULL,
  estado              VARCHAR(20) NOT NULL,
  descripcion         TEXT,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE data_quality_checks
  ADD CONSTRAINT ck_dqc_estado CHECK (estado IN ('ok', 'alerta'));

ALTER TABLE data_quality_checks
  ADD CONSTRAINT fk_dqc_sync
  FOREIGN KEY (id_sync) REFERENCES sync_metadata (id)
  ON UPDATE CASCADE ON DELETE CASCADE;

CREATE INDEX IF NOT EXISTS ix_dqc_tabla ON data_quality_checks (tabla_origen);
CREATE INDEX IF NOT EXISTS ix_dqc_sync ON data_quality_checks (id_sync);
CREATE INDEX IF NOT EXISTS ix_dqc_estado ON data_quality_checks (estado);
CREATE INDEX IF NOT EXISTS ix_dqc_fecha ON data_quality_checks (created_at DESC);
