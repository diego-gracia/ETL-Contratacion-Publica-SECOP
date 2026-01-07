"""
Cliente API SECOP.
Maneja descargas de páginas desde el API SECOP.
"""
import time
from typing import Any, Dict, List, Optional
import requests
from settings import (
    API_URL,
    PAGE_SIZE,
    APP_TOKEN,
    MAX_RETRIES,
    INITIAL_RETRY_DELAY,
    API_REQUEST_TIMEOUT,
)


def fetch_page(
    page_number: int,
    app_token: Optional[str] = None,
    created_at_filter: Optional[str] = None,
    page_size: int = PAGE_SIZE,
) -> List[Dict[str, Any]]:
    """
    Descarga una página del API SECOP.
    
    Args:
        page_number: Número de página (comienza en 1)
        app_token: Token de aplicación (por defecto usa el de settings)
        created_at_filter: Filtro de fecha (ej: '2025-01-01T00:00:00')
        page_size: Tamaño de la página
    
    Returns:
        Lista de registros
    
    Raises:
        requests.RequestException: Si agota reintentos
    """
    if app_token is None:
        app_token = APP_TOKEN
    
    # Construir query SOCRATA
    socrata_query = "select * "
    if created_at_filter:
        socrata_query += f"where :created_at > '{created_at_filter}' "
    socrata_query += "order by :created_at asc, :id asc"
    
    params = {
        "pageNumber": page_number,
        "pageSize": page_size,
        "query": socrata_query,
        "app_token": app_token,
    }
    
    retry_count = 0
    delay = INITIAL_RETRY_DELAY
    
    while retry_count <= MAX_RETRIES:
        try:
            response = requests.get(
                API_URL,
                params=params,
                timeout=API_REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            
            data = response.json()
            
            # Reiniciar delay después de éxito
            delay = INITIAL_RETRY_DELAY
            
            # El endpoint devuelve una lista directa
            if isinstance(data, list):
                return data
            return []
        
        except requests.exceptions.Timeout:
            retry_count += 1
            if retry_count > MAX_RETRIES:
                raise
            print(f"Timeout en página {page_number}. Reintentando en {delay}s... "
                  f"(intento {retry_count}/{MAX_RETRIES})")
            time.sleep(delay)
            delay *= 2
        
        except requests.exceptions.ConnectionError:
            retry_count += 1
            if retry_count > MAX_RETRIES:
                raise
            print(f"Error de conexión en página {page_number}. Reintentando en {delay}s... "
                  f"(intento {retry_count}/{MAX_RETRIES})")
            time.sleep(delay)
            delay *= 2
        
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:  # Rate limit
                retry_count += 1
                if retry_count > MAX_RETRIES:
                    raise
                print(f"Rate limit (429) en página {page_number}. Reintentando en {delay}s... "
                      f"(intento {retry_count}/{MAX_RETRIES})")
                time.sleep(delay)
                delay *= 2
            else:
                raise
    
    raise RuntimeError(f"No se pudo obtener página {page_number} tras {MAX_RETRIES} reintentos")
