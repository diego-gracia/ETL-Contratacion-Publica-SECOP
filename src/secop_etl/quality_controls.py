"""
Controles de calidad de datos.
Funciones genéricas reutilizables para validar datos ingestionados.
"""
from typing import Any, Dict, List, Optional, Tuple
from psycopg2.extras import RealDictCursor


# ============================================================================
# FUNCIONES GENÉRICAS DE CONTROL
# ============================================================================

def check_unicidad(
    conn,
    tabla: str,
    campos: List[str],
    id_sync: int,
    nuevos_ids: List[int],
    id_column_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Detecta duplicados en los datos recién ingestionados.
    
    Args:
        conn: Conexión a BD
        tabla: Nombre de la tabla
        campos: Lista de columnas que conforman la clave única
        id_sync: ID de sincronización
        nuevos_ids: IDs de registros recién insertados
        id_column_name: Nombre de la columna ID (por defecto: id_{tabla})
    
    Returns:
        Dict con resultado del control
    """
    if not nuevos_ids:
        return _crear_resultado_ok(tabla, "check_unicidad", id_sync)
    
    try:
        if id_column_name is None:
            id_column_name = f"id_{tabla.rstrip('s')}"
        
        campos_str = ", ".join(campos)
        placeholders = ",".join(["%s"] * len(nuevos_ids))
        
        sql = f"""
        SELECT {campos_str}, COUNT(*) as cnt
        FROM {tabla}
        WHERE {id_column_name} IN ({placeholders})
        GROUP BY {campos_str}
        HAVING COUNT(*) > 1;
        """
        
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, nuevos_ids)
            duplicados = cur.fetchall()
        
        if duplicados:
            descripcion = f"Se encontraron {len(duplicados)} grupo(s) de duplicados en campos: {', '.join(campos)}"
            return _crear_resultado_alerta(
                tabla, "check_unicidad", id_sync, descripcion
            )
        
        return _crear_resultado_ok(tabla, "check_unicidad", id_sync)
    
    except Exception as e:
        return _crear_resultado_error(tabla, "check_unicidad", id_sync, str(e))


def check_no_null(
    conn,
    tabla: str,
    campo: str,
    id_sync: int,
    nuevos_ids: List[int],
    id_column_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Verifica que un campo no sea NULL ni "NO DEFINIDO".
    
    Args:
        conn: Conexión a BD
        tabla: Nombre de la tabla
        campo: Nombre de la columna a validar
        id_sync: ID de sincronización
        nuevos_ids: IDs de registros recién insertados
        id_column_name: Nombre de la columna ID (por defecto: id_{tabla})
    
    Returns:
        Dict con resultado del control
    """
    if not nuevos_ids:
        return _crear_resultado_ok(tabla, f"check_no_null[{campo}]", id_sync)
    
    try:
        if id_column_name is None:
            id_column_name = f"id_{tabla.rstrip('s')}"
        
        placeholders = ",".join(["%s"] * len(nuevos_ids))
        
        sql = f"""
        SELECT COUNT(*) as cnt
        FROM {tabla}
        WHERE {id_column_name} IN ({placeholders})
        AND ({campo} IS NULL OR {campo} = '' OR {campo} = 'NO DEFINIDO');
        """
        
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, nuevos_ids)
            result = cur.fetchone()
            count_nulos = result["cnt"] if result else 0
        
        if count_nulos > 0:
            descripcion = f"Campo '{campo}' tiene {count_nulos} valor(es) nulo(s) o undefined"
            return _crear_resultado_alerta(
                tabla, f"check_no_null[{campo}]", id_sync, descripcion
            )
        
        return _crear_resultado_ok(tabla, f"check_no_null[{campo}]", id_sync)
    
    except Exception as e:
        return _crear_resultado_error(
            tabla, f"check_no_null[{campo}]", id_sync, str(e)
        )


def check_rango_numerico(
    conn,
    tabla: str,
    campo: str,
    min_val: Optional[float],
    max_val: Optional[float],
    id_sync: int,
    nuevos_ids: List[int],
    id_column_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Valida que un campo numérico esté dentro de un rango.
    
    Args:
        conn: Conexión a BD
        tabla: Nombre de la tabla
        campo: Nombre de la columna numérica
        min_val: Valor mínimo (None = sin límite inferior)
        max_val: Valor máximo (None = sin límite superior)
        id_sync: ID de sincronización
        nuevos_ids: IDs de registros recién insertados
        id_column_name: Nombre de la columna ID (por defecto: id_{tabla})
    
    Returns:
        Dict con resultado del control
    """
    if not nuevos_ids:
        return _crear_resultado_ok(tabla, f"check_rango_numerico[{campo}]", id_sync)
    
    try:
        if id_column_name is None:
            id_column_name = f"id_{tabla.rstrip('s')}"
        
        placeholders = ",".join(["%s"] * len(nuevos_ids))
        condiciones = [f"{id_column_name} IN ({placeholders})"]
        params = nuevos_ids.copy()
        
        if min_val is not None:
            condiciones.append(f"{campo} < %s")
            params.append(min_val)
        
        if max_val is not None:
            condiciones.append(f"{campo} > %s")
            params.append(max_val)
        
        where_clause = " AND ".join(condiciones)
        sql = f"""
        SELECT COUNT(*) as cnt
        FROM {tabla}
        WHERE {where_clause};
        """
        
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            result = cur.fetchone()
            count_fuera_rango = result["cnt"] if result else 0
        
        if count_fuera_rango > 0:
            rango = f"[{min_val}, {max_val}]"
            descripcion = f"Campo '{campo}' tiene {count_fuera_rango} valor(es) fuera del rango {rango}"
            return _crear_resultado_alerta(
                tabla, f"check_rango_numerico[{campo}]", id_sync, descripcion
            )
        
        return _crear_resultado_ok(tabla, f"check_rango_numerico[{campo}]", id_sync)
    
    except Exception as e:
        return _crear_resultado_error(
            tabla, f"check_rango_numerico[{campo}]", id_sync, str(e)
        )


def check_coherencia_fechas(
    conn,
    tabla: str,
    campo_inicio: str,
    campo_fin: str,
    id_sync: int,
    nuevos_ids: List[int],
    id_column_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Verifica que fecha_inicio <= fecha_fin.
    
    Args:
        conn: Conexión a BD
        tabla: Nombre de la tabla
        campo_inicio: Nombre de la columna fecha inicial
        campo_fin: Nombre de la columna fecha final
        id_sync: ID de sincronización
        nuevos_ids: IDs de registros recién insertados
        id_column_name: Nombre de la columna ID (por defecto: id_{tabla})
    
    Returns:
        Dict con resultado del control
    """
    if not nuevos_ids:
        return _crear_resultado_ok(
            tabla, f"check_coherencia_fechas[{campo_inicio}-{campo_fin}]", id_sync
        )
    
    try:
        if id_column_name is None:
            id_column_name = f"id_{tabla.rstrip('s')}"
        
        placeholders = ",".join(["%s"] * len(nuevos_ids))
        
        sql = f"""
        SELECT COUNT(*) as cnt
        FROM {tabla}
        WHERE {id_column_name} IN ({placeholders})
        AND {campo_inicio} IS NOT NULL
        AND {campo_fin} IS NOT NULL
        AND {campo_inicio} > {campo_fin};
        """
        
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, nuevos_ids)
            result = cur.fetchone()
            count_incoherente = result["cnt"] if result else 0
        
        if count_incoherente > 0:
            descripcion = f"{count_incoherente} registro(s) con {campo_inicio} > {campo_fin}"
            return _crear_resultado_alerta(
                tabla,
                f"check_coherencia_fechas[{campo_inicio}-{campo_fin}]",
                id_sync,
                descripcion,
            )
        
        return _crear_resultado_ok(
            tabla, f"check_coherencia_fechas[{campo_inicio}-{campo_fin}]", id_sync
        )
    
    except Exception as e:
        return _crear_resultado_error(
            tabla,
            f"check_coherencia_fechas[{campo_inicio}-{campo_fin}]",
            id_sync,
            str(e),
        )


def check_referencia_fk(
    conn,
    tabla: str,
    campo_fk: str,
    tabla_referenciada: str,
    campo_referenciado: str,
    id_sync: int,
    nuevos_ids: List[int],
    id_column_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Valida que las FK existan en la tabla referenciada.
    
    Args:
        conn: Conexión a BD
        tabla: Nombre de la tabla con la FK
        campo_fk: Nombre de la columna con la FK
        tabla_referenciada: Tabla a la que apunta la FK
        campo_referenciado: Campo PK de la tabla referenciada
        id_sync: ID de sincronización
        nuevos_ids: IDs de registros recién insertados
        id_column_name: Nombre de la columna ID (por defecto: id_{tabla})
    
    Returns:
        Dict con resultado del control
    """
    if not nuevos_ids:
        return _crear_resultado_ok(
            tabla, f"check_referencia_fk[{campo_fk}]", id_sync
        )
    
    try:
        if id_column_name is None:
            id_column_name = f"id_{tabla.rstrip('s')}"
        
        placeholders = ",".join(["%s"] * len(nuevos_ids))
        
        sql = f"""
        SELECT COUNT(*) as cnt
        FROM {tabla} t
        WHERE {id_column_name} IN ({placeholders})
        AND {campo_fk} IS NOT NULL
        AND NOT EXISTS (
            SELECT 1 FROM {tabla_referenciada} tr
            WHERE tr.{campo_referenciado} = t.{campo_fk}
        );
        """
        
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, nuevos_ids)
            result = cur.fetchone()
            count_invalido = result["cnt"] if result else 0
        
        if count_invalido > 0:
            descripcion = f"{count_invalido} registro(s) con FK '{campo_fk}' que no existen en {tabla_referenciada}"
            return _crear_resultado_alerta(
                tabla, f"check_referencia_fk[{campo_fk}]", id_sync, descripcion
            )
        
        return _crear_resultado_ok(tabla, f"check_referencia_fk[{campo_fk}]", id_sync)
    
    except Exception as e:
        return _crear_resultado_error(
            tabla, f"check_referencia_fk[{campo_fk}]", id_sync, str(e)
        )


# ============================================================================
# FUNCIONES DE PERSISTENCIA
# ============================================================================

def registrar_alerta(
    conn,
    id_sync: int,
    tabla_origen: str,
    tipo_control: str,
    estado: str,
    descripcion: Optional[str] = None,
) -> None:
    """
    Registra una alerta en data_quality_checks.
    
    Args:
        conn: Conexión a BD
        id_sync: ID de sincronización
        tabla_origen: Tabla validada
        tipo_control: Tipo de control ejecutado
        estado: 'ok' o 'alerta'
        descripcion: Descripción del problema (si aplica)
    """
    sql = """
    INSERT INTO data_quality_checks (id_sync, tabla_origen, tipo_control, estado, descripcion)
    VALUES (%s, %s, %s, %s, %s);
    """
    
    with conn.cursor() as cur:
        cur.execute(sql, (id_sync, tabla_origen, tipo_control, estado, descripcion))


def registrar_controles_batch(
    conn, id_sync: int, resultados: List[Dict[str, Any]]
) -> None:
    """
    Registra múltiples resultados de controles en bulk.
    
    Args:
        conn: Conexión a BD
        id_sync: ID de sincronización
        resultados: Lista de dicts con {tabla, tipo_control, estado, descripcion}
    """
    sql = """
    INSERT INTO data_quality_checks (id_sync, tabla_origen, tipo_control, estado, descripcion)
    VALUES (%s, %s, %s, %s, %s);
    """
    
    with conn.cursor() as cur:
        for resultado in resultados:
            cur.execute(
                sql,
                (
                    id_sync,
                    resultado["tabla"],
                    resultado["tipo_control"],
                    resultado["estado"],
                    resultado.get("descripcion"),
                ),
            )
    
    conn.commit()


# ============================================================================
# FUNCIONES DE UTILIDAD INTERNA
# ============================================================================

def _crear_resultado_ok(tabla: str, tipo_control: str, id_sync: int) -> Dict[str, Any]:
    """Crea un resultado exitoso."""
    return {
        "tabla": tabla,
        "tipo_control": tipo_control,
        "id_sync": id_sync,
        "estado": "ok",
        "descripcion": None,
    }


def _crear_resultado_alerta(
    tabla: str, tipo_control: str, id_sync: int, descripcion: str
) -> Dict[str, Any]:
    """Crea un resultado con alerta."""
    return {
        "tabla": tabla,
        "tipo_control": tipo_control,
        "id_sync": id_sync,
        "estado": "alerta",
        "descripcion": descripcion,
    }


def _crear_resultado_error(
    tabla: str, tipo_control: str, id_sync: int, error_msg: str
) -> Dict[str, Any]:
    """Crea un resultado con error."""
    return {
        "tabla": tabla,
        "tipo_control": tipo_control,
        "id_sync": id_sync,
        "estado": "alerta",
        "descripcion": f"Error en control: {error_msg}",
    }
