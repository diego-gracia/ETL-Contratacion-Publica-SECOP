"""
Orquestrador de sincronización SECOP.
Maneja la lógica de descarga incremental e ingesta de datos.
"""
import time
from typing import Optional
from settings import (
    BATCH_SIZE,
    PAGE_SIZE,
    MAX_PAGES_PER_RUN,
    SLEEP_BETWEEN_PAGES,
)
from api_client import fetch_page
from database import (
    get_last_created_at,
    update_sync_metadata,
    insert_contratos_batch,
    refresh_contratos_ultima_version,
    get_or_create_sync_id,
    get_inserted_ids_by_tabla,
)
from quality_controls import (
    check_unicidad,
    check_no_null,
    check_rango_numerico,
    check_coherencia_fechas,
    check_referencia_fk,
    registrar_controles_batch,
)


def sync_secop_contratos(conn, max_pages: Optional[int] = None) -> int:
    """
    Sincroniza contratos desde el API SECOP.
    
    Flujo:
    1. Obtiene el MAX(created_at) de contratos ya descargados
    2. Descarga páginas del API filtrando por created_at
    3. Procesa en chunks y persiste
    4. Actualiza metadata de sincronización
    
    Args:
        conn: Conexión a la BD
        max_pages: Límite de páginas (None = sin límite)
    
    Returns:
        Cantidad total de registros procesados
    """
    # Obtener punto de partida
    last_created_at = get_last_created_at(conn)
    print(f"Iniciando sincronización desde: {last_created_at}")
    
    if max_pages is None:
        max_pages = MAX_PAGES_PER_RUN if MAX_PAGES_PER_RUN > 0 else float('inf')
    
    total_inserted = 0
    page_number = 1
    pages_fetched = 0
    last_max_created_at = last_created_at
    
    try:
        while pages_fetched < max_pages:
            # Descargar página del API
            print(f"\nDescargando página {page_number}...")
            records = fetch_page(
                page_number=page_number,
                created_at_filter=last_created_at,
                page_size=PAGE_SIZE,
            )
            
            # Si no hay más registros, finalizar
            if not records:
                print(f"Fin de datos (página {page_number} vacía)")
                break
            
            print(f"   Recibidos: {len(records)} registros")
            
            # Procesar en chunks (BATCH_SIZE)
            for chunk_start in range(0, len(records), BATCH_SIZE):
                chunk = records[chunk_start:chunk_start + BATCH_SIZE]
                
                # Insertar chunk
                inserted = insert_contratos_batch(conn, chunk)
                conn.commit()
                
                # Actualizar contadores
                total_inserted += inserted
                
                # Obtener el MAX(created_at) de este chunk para metadatos
                if chunk and chunk[-1].get(":created_at"):
                    last_max_created_at = chunk[-1][":created_at"]
                
                print(f"   Chunk {chunk_start // BATCH_SIZE + 1}: "
                      f"Insertados {inserted}/{len(chunk)} registros")
            
            # Pausa entre páginas
            page_number += 1
            pages_fetched += 1
            time.sleep(SLEEP_BETWEEN_PAGES)
        
        # Actualizar metadata de sincronización y obtener ID de sync
        print(f"\nActualizando metadata de sincronización...")
        id_sync = get_or_create_sync_id(conn, last_max_created_at, total_inserted)
        
        # Obtener IDs de registros insertados para validar
        print(f"Preparando datos para controles de calidad...")
        ids_por_tabla = get_inserted_ids_by_tabla(conn, id_sync)
        
        # Ejecutar controles de calidad
        print(f"Ejecutando controles de calidad...")
        run_quality_checks(conn, id_sync, ids_por_tabla)
        
        # Actualizar tabla de contratos versión más reciente
        print(f"Actualizando tabla de contratos más recientes...")
        refresh_contratos_ultima_version(conn)
        
        print(f"\nSincronización completada:")
        print(f"   Total insertados: {total_inserted}")
        print(f"   Páginas procesadas: {pages_fetched}")
        print(f"   Último created_at: {last_max_created_at}")
        
        return total_inserted
    
    except Exception as e:
        conn.rollback()
        print(f"\nError durante sincronización: {e}")
        raise


def run_quality_checks(conn, id_sync: int, ids_por_tabla: dict) -> None:
    """
    Ejecuta todos los controles de calidad sobre datos recién ingestionados.
    Las alertas se registran pero NO interrumpen el proceso.
    
    Args:
        conn: Conexión a BD
        id_sync: ID de sincronización
        ids_por_tabla: Dict con estructura {tabla: [ids]} de registros a validar
    """
    resultados = []
    
    # Obtener IDs de contratos recién insertados
    ids_contratos = ids_por_tabla.get("contratos", [])
    
    if not ids_contratos:
        print("   No hay registros para validar")
        return
    
    # ========================================================================
    # CONTRATOS_ULTIMA_VERSION: Unicidad
    # ========================================================================
    resultado = check_unicidad(
        conn, "contratos_ultima_version", ["numero_contrato", "numero_proceso"], id_sync, ids_contratos, id_column_name="id_contrato"
    )
    resultados.append(resultado)
    if resultado["estado"] == "alerta":
        print(f"   ⚠️  ALERTA: {resultado['tipo_control']} - {resultado['descripcion']}")
    
    # ========================================================================
    # CONTRATOS: Completitud
    # ========================================================================
    campos_requeridos = ["numero_contrato"]
    for campo in campos_requeridos:
        resultado = check_no_null(conn, "contratos", campo, id_sync, ids_contratos)
        resultados.append(resultado)
        if resultado["estado"] == "alerta":
            print(f"   ⚠️  ALERTA: {resultado['tipo_control']} - {resultado['descripcion']}")
    
    # ========================================================================
    # CONTRATOS: Rango numérico (valor_contrato >= 0)
    # ========================================================================
    resultado = check_rango_numerico(
        conn, "contratos", "valor_contrato", 0, None, id_sync, ids_contratos
    )
    resultados.append(resultado)
    if resultado["estado"] == "alerta":
        print(f"   ⚠️  ALERTA: {resultado['tipo_control']} - {resultado['descripcion']}")
    
    # ========================================================================
    # CONTRATOS: Coherencia de fechas
    # ========================================================================
    resultado = check_coherencia_fechas(
        conn,
        "contratos",
        "fecha_inicio_ejecucion",
        "fecha_fin_ejecucion",
        id_sync,
        ids_contratos,
    )
    resultados.append(resultado)
    if resultado["estado"] == "alerta":
        print(f"   ⚠️  ALERTA: {resultado['tipo_control']} - {resultado['descripcion']}")
    
    # ========================================================================
    # CONTRATOS: Referencias FK
    # ========================================================================
    resultado = check_referencia_fk(
        conn, "contratos", "id_entidad", "entidad", "id_entidad", id_sync, ids_contratos
    )
    resultados.append(resultado)
    if resultado["estado"] == "alerta":
        print(f"   ⚠️  ALERTA: {resultado['tipo_control']} - {resultado['descripcion']}")
    
    resultado = check_referencia_fk(
        conn, "contratos", "id_proveedor", "proveedor", "id_proveedor", id_sync, ids_contratos
    )
    resultados.append(resultado)
    if resultado["estado"] == "alerta":
        print(f"   ⚠️  ALERTA: {resultado['tipo_control']} - {resultado['descripcion']}")
    
    # Persistir todos los resultados
    print(f"   Guardando {len(resultados)} resultado(s) de controles...")
    registrar_controles_batch(conn, id_sync, resultados)
    print("   Controles de calidad completados")