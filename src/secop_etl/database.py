"""
Gestión de base de datos PostgreSQL.
Conexiones, operaciones CRUD, e inserciones por lotes.
"""
from typing import Any, Dict, List, Tuple
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from settings import DATABASE_URL, INITIAL_DATE
from data_transformer import normalize_record


# ============================================================================
# CONEXIÓN
# ============================================================================

def init_database(conn) -> None:
    """
    Ejecuta el script de creación de tablas si no existen.
    Se ejecuta al conectar por primera vez.
    
    Args:
        conn: Conexión a la BD
    """
    # Verificar si el schema ya existe (checando si existe tabla tipo_entidad)
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'tipo_entidad'
            """)
            tabla_existe = cur.fetchone()
        
        if tabla_existe:
            print("Schema de base de datos ya existe, saltando inicialización")
            return
    except Exception:
        pass  # Si hay error, proceder con la inicialización
    
    schema_path = os.path.join(
        os.path.dirname(__file__),
        '..',
        '..',
        'sql',
        'schema_creation.sql'
    )
    
    if not os.path.exists(schema_path):
        print(f"Advertencia: No se encontró el archivo de schema en {schema_path}")
        return
    
    try:
        with open(schema_path, 'r', encoding='utf-8') as f:
            schema_sql = f.read()
        
        with conn.cursor() as cur:
            cur.execute(schema_sql)
        
        conn.commit()
        print("Schema de base de datos inicializado correctamente")
    except Exception as e:
        conn.rollback()
        raise RuntimeError(f"Error al inicializar el schema de la base de datos: {e}")


def get_connection():
    """Crea una nueva conexión a la BD."""
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False
    return conn


# ============================================================================
# CONSULTAS GENERALES
# ============================================================================

def get_last_created_at(conn) -> str:
    """
    Obtiene el MAX(created_at) de la tabla contratos.
    Si no hay registros, retorna la fecha inicial.
    
    Args:
        conn: Conexión a la BD
    
    Returns:
        Fecha ISO (string)
    """
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT MAX(created_at) as max_date FROM contratos;")
            row = cur.fetchone()
            if row and row.get("max_date"):
                return row["max_date"].isoformat()
    except psycopg2.Error:
        pass
    
    return INITIAL_DATE


def update_sync_metadata(conn, tabla_name: str, last_created_at: str, registros_procesados: int) -> None:
    """
    Actualiza o inserta metadata de sincronización.
    La tabla sync_metadata debe existir en la BD (creada por init_database).
    
    Args:
        conn: Conexión a la BD
        tabla_name: Nombre de la tabla (ej: 'contratos')
        last_created_at: Último created_at procesado
        registros_procesados: Cantidad de registros ingestionados
    """
    sql = """
    INSERT INTO sync_metadata (tabla_name, last_created_at, last_sync_at, registros_procesados)
    VALUES (%s, %s, NOW(), %s)
    ON CONFLICT (tabla_name) DO UPDATE SET
        last_created_at = EXCLUDED.last_created_at,
        last_sync_at = NOW(),
        registros_procesados = sync_metadata.registros_procesados + EXCLUDED.registros_procesados;
    """
    
    with conn.cursor() as cur:
        cur.execute(sql, (tabla_name, last_created_at, registros_procesados))
    conn.commit()


# ============================================================================
# OPERACIONES UPSERT (para dimensiones)
# ============================================================================

def upsert_returning_id(cur, sql: str, params: Tuple[Any, ...]) -> int:
    """Ejecuta un UPSERT y retorna el ID."""
    cur.execute(sql, params)
    row = cur.fetchone()
    if not row:
        raise RuntimeError("No se pudo obtener el ID (RETURNING vacío).")
    return int(row[0])


def get_or_create_tipo_entidad(cur, nivel_entidad: str) -> int:
    sql = """
    INSERT INTO tipo_entidad (nivel_entidad)
    VALUES (%s)
    ON CONFLICT (nivel_entidad) DO UPDATE SET nivel_entidad = EXCLUDED.nivel_entidad
    RETURNING id_tipo_entidad;
    """
    return upsert_returning_id(cur, sql, (nivel_entidad,))


def get_or_create_locacion(cur, departamento: str, municipio: str) -> int:
    sql = """
    INSERT INTO locacion (departamento, municipio)
    VALUES (%s, %s)
    ON CONFLICT (departamento, municipio) DO UPDATE
      SET departamento = EXCLUDED.departamento, municipio = EXCLUDED.municipio
    RETURNING id_locacion;
    """
    return upsert_returning_id(cur, sql, (departamento, municipio))


def get_or_create_entidad(
    cur,
    id_tipo_entidad: int,
    codigo_entidad: str,
    nombre_entidad: str,
    nit_entidad: str,
    id_locacion: int,
) -> int:
    sql = """
    INSERT INTO entidad (id_tipo_entidad, codigo_entidad, nombre_entidad, nit_entidad, id_locacion)
    VALUES (%s, %s, %s, %s, %s)
    ON CONFLICT (codigo_entidad) DO UPDATE SET
      id_tipo_entidad = EXCLUDED.id_tipo_entidad,
      nombre_entidad = EXCLUDED.nombre_entidad,
      nit_entidad = EXCLUDED.nit_entidad,
      id_locacion = EXCLUDED.id_locacion
    RETURNING id_entidad;
    """
    return upsert_returning_id(cur, sql, (id_tipo_entidad, codigo_entidad, nombre_entidad, nit_entidad, id_locacion))


def get_or_create_estado(cur, estado: str) -> int:
    sql = """
    INSERT INTO estados (estado)
    VALUES (%s)
    ON CONFLICT (estado) DO UPDATE SET estado = EXCLUDED.estado
    RETURNING id_estado;
    """
    return upsert_returning_id(cur, sql, (estado,))


def get_or_create_modalidad(cur, tipo_modalidad: str) -> int:
    sql = """
    INSERT INTO modalidad_contratacion (tipo_modalidad)
    VALUES (%s)
    ON CONFLICT (tipo_modalidad) DO UPDATE SET tipo_modalidad = EXCLUDED.tipo_modalidad
    RETURNING id_modalidad;
    """
    return upsert_returning_id(cur, sql, (tipo_modalidad,))


def get_or_create_tipo_contrato(cur, tipo_contrato: str) -> int:
    sql = """
    INSERT INTO tipos_contratos (tipo_contrato)
    VALUES (%s)
    ON CONFLICT (tipo_contrato) DO UPDATE SET tipo_contrato = EXCLUDED.tipo_contrato
    RETURNING id_tipo_contrato;
    """
    return upsert_returning_id(cur, sql, (tipo_contrato,))


def get_or_create_origen(cur, origen: str) -> int:
    sql = """
    INSERT INTO origenes (origen)
    VALUES (%s)
    ON CONFLICT (origen) DO UPDATE SET origen = EXCLUDED.origen
    RETURNING id_origen;
    """
    return upsert_returning_id(cur, sql, (origen,))


def get_or_create_proveedor(
    cur,
    tipo_documento: str,
    documento: str,
    nombre_razon_social: str,
) -> int:
    sql = """
    INSERT INTO proveedor (tipo_documento_proveedor, documento_proveedor, nombre_razon_social_proveedor)
    VALUES (%s, %s, %s)
    ON CONFLICT (tipo_documento_proveedor, documento_proveedor) DO UPDATE SET
      nombre_razon_social_proveedor = EXCLUDED.nombre_razon_social_proveedor
    RETURNING id_proveedor;
    """
    return upsert_returning_id(cur, sql, (tipo_documento, documento, nombre_razon_social))


# ============================================================================
# INSERCIONES POR LOTES
# ============================================================================

def insert_contratos_batch(conn, records: List[Dict[str, Any]]) -> int:
    """
    Inserta un lote de contratos (SIN UPSERT).
    Solo INSERT, porque cada registro es un evento nuevo.
    
    Args:
        conn: Conexión a BD
        records: Lista de diccionarios normalizados
    
    Returns:
        Cantidad de registros insertados
    """
    count = 0
    with conn.cursor() as cur:
        for rec in records:
            # Normalizar el registro
            normalized = normalize_record(rec)
            
            # Si faltan campos críticos, omitir
            if not normalized["numero_contrato"] or not normalized["codigo_entidad"]:
                continue
            
            # Obtener o crear dimensiones
            id_tipo_entidad = get_or_create_tipo_entidad(cur, normalized["nivel_entidad"])
            id_locacion = get_or_create_locacion(cur, normalized["departamento"], normalized["municipio"])
            id_entidad = get_or_create_entidad(
                cur,
                id_tipo_entidad,
                normalized["codigo_entidad"],
                normalized["nombre_entidad"],
                normalized["nit_entidad"],
                id_locacion,
            )
            
            id_estado = get_or_create_estado(cur, normalized["estado"])
            id_modalidad = get_or_create_modalidad(cur, normalized["modalidad"])
            id_tipo_contrato = get_or_create_tipo_contrato(cur, normalized["tipo_contrato"])
            id_origen = get_or_create_origen(cur, normalized["origen"])
            
            id_proveedor = get_or_create_proveedor(
                cur,
                normalized["tipo_documento_proveedor"],
                normalized["documento_proveedor"],
                normalized["nombre_razon_social_proveedor"],
            )
            
            # INSERT contrato (sin UPSERT, cada registro es un evento)
            sql = """
            INSERT INTO contratos (
              id_entidad, id_modalidad, id_estado, objeto_contrato, objeto_proceso, id_tipo_contrato,
              fecha_firma, fecha_inicio_ejecucion, fecha_fin_ejecucion, numero_contrato, numero_proceso,
              valor_contrato, url_contrato, id_origen, id_proveedor, created_at
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s);
            """
            cur.execute(sql, (
                id_entidad,
                id_modalidad,
                id_estado,
                normalized["objeto_contrato"],
                normalized["objeto_proceso"],
                id_tipo_contrato,
                normalized["fecha_firma"],
                normalized["fecha_inicio"],
                normalized["fecha_fin"],
                normalized["numero_contrato"],
                normalized["numero_proceso"],
                normalized["valor_contrato"],
                normalized["url_contrato"],
                id_origen,
                id_proveedor,
                normalized["created_at"],
            ))
            count += 1
    
    return count


# ============================================================================
# ACTUALIZACIÓN DE MATERIALIZED VIEW
# ============================================================================

def refresh_contratos_ultima_version(conn) -> None:
    """
    Actualiza la tabla contratos_ultima_version con los registros más recientes.
    Se ejecuta después de completar la ingesta de datos.
    
    La tabla contiene el estado actual de cada contrato (identificado por 
    numero_contrato y numero_proceso), seleccionando el registro más reciente.
    
    Args:
        conn: Conexión a la BD
    """
    sql = """
    TRUNCATE TABLE contratos_ultima_version;

    INSERT INTO contratos_ultima_version
    SELECT DISTINCT ON (c.numero_contrato, c.numero_proceso)
           c.*
    FROM contratos c
    ORDER BY
      c.numero_contrato,
      c.numero_proceso,
      c.created_at DESC,
      c.id_contrato DESC;
    """
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()
        print("Tabla contratos_ultima_version actualizada correctamente")
    except Exception as e:
        conn.rollback()
        raise RuntimeError(f"Error al actualizar contratos_ultima_version: {e}")


# ============================================================================
# CONTROLES DE CALIDAD
# ============================================================================

def get_or_create_sync_id(conn, last_created_at: str, registros_procesados: int) -> int:
    """
    Obtiene o crea un registro de sincronización en sync_metadata.
    
    Args:
        conn: Conexión a la BD
        last_created_at: Último created_at procesado
        registros_procesados: Cantidad de registros ingestionados
    
    Returns:
        ID del registro de sync_metadata
    """
    sql = """
    INSERT INTO sync_metadata (tabla_name, last_created_at, last_sync_at, registros_procesados)
    VALUES ('contratos', %s, NOW(), %s)
    ON CONFLICT (tabla_name) DO UPDATE SET
        last_created_at = EXCLUDED.last_created_at,
        last_sync_at = NOW(),
        registros_procesados = sync_metadata.registros_procesados + EXCLUDED.registros_procesados
    RETURNING id;
    """
    
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(sql, (last_created_at, registros_procesados))
        row = cur.fetchone()
    
    conn.commit()
    return int(row["id"]) if row else None


def get_inserted_ids_by_tabla(conn, id_sync: int) -> dict:
    """
    Obtiene los IDs de registros insertados por tabla en una sincronización.
    Retorna un dict tabla -> lista de IDs.
    
    Args:
        conn: Conexión a la BD
        id_sync: ID de la sincronización
    
    Returns:
        Dict con estructura {tabla: [ids]}
    """
    result = {}
    
    try:
        # Obtener IDs de contratos más recientes (últimos N registros por id_sync)
        sql = """
        SELECT id_contrato
        FROM contratos
        WHERE created_at >= (
            SELECT COALESCE(last_created_at, NOW()) 
            FROM sync_metadata 
            WHERE id = %s
        )
        AND created_at <= NOW()
        ORDER BY id_contrato DESC
        LIMIT 10000;
        """
        
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, (id_sync,))
            rows = cur.fetchall()
            result["contratos"] = [int(row["id_contrato"]) for row in rows]
    
    except Exception as e:
        print(f"Advertencia: No se pudieron obtener IDs para validar: {e}")
        result["contratos"] = []
    
    return result
