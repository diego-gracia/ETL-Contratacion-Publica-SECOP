"""
Transformación y normalización de registros del API SECOP.
Convierte datos crudos a formato limpio y consistente.
"""
import re
import unicodedata
from typing import Any, Dict, Optional
from dateutil import parser as dtparser


def normalize_unicode(value: str) -> str:
    """
    Normaliza caracteres Unicode corrupto.
    Mantiene acentos y mayúsculas, solo normaliza la codificación.
    """
    if not value:
        return value
    
    value = unicodedata.normalize('NFKC', value)
    
    return value


def clean_whitespace(value: str) -> str:
    """
    Limpia espacios en blanco:
    - Remueve espacios múltiples (sustituye por un solo espacio)
    - Remueve espacios al inicio/final (trim)
    - Remueve caracteres de control
    """
    if not value:
        return value
    
    # Remover caracteres de control (no alfanuméricos, espacios, acentos)
    value = ''.join(char for char in value if not unicodedata.category(char).startswith('C'))
    
    # Reemplazar espacios múltiples con un solo espacio
    value = re.sub(r'\s+', ' ', value)
    
    # Trim
    return value.strip()


def clean_field(value: str) -> str:
    """
    Limpieza estándar para todos los campos:
    - Normaliza Unicode
    - Limpia whitespace
    - Remueve caracteres especiales indeseados (* / // @ # $ % ^ & | < > ? +)
    - Convierte a MAYÚSCULAS SOSTENIDAS
    - Mantiene acentos
    
    Usado para: TODOS los campos categóricos y de texto
    """
    value = normalize_string(value)
    
    # Normalizar Unicode primero
    value = normalize_unicode(value)
    
    # Remover caracteres especiales
    value = re.sub(r'[*//\\@#$%^&|<>?+]', '', value)
    
    # Limpiar whitespace
    value = clean_whitespace(value)
    
    # Convertir a MAYÚSCULAS SOSTENIDAS
    value = value.upper()
    
    return value


def parse_dt(value: Optional[str]) -> Optional[str]:
    """Convierte fechas ISO a string ISO normalizado."""
    if not value:
        return None
    try:
        return dtparser.isoparse(value).isoformat()
    except Exception:
        return value


def normalize_int(value: Any) -> Optional[int]:
    """Normaliza valores a enteros."""
    if value is None:
        return None
    
    if isinstance(value, (int, float)):
        return int(value)
    
    s = str(value).strip()
    if s == "":
        return None
    
    s = s.replace(".", "").replace(",", "")
    try:
        return int(s)
    except ValueError:
        return None


def normalize_string(value: Any) -> str:
    """Normaliza valores a string."""
    if not value:
        return "NO DEFINIDO"
    return str(value).strip()


def normalize_record(rec: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normaliza un registro del API SECOP.
    Extrae, valida y limpia todos los campos necesarios.
    
    Limpieza aplicada a todos los campos:
    - Normaliza Unicode
    - Limpia whitespace (espacios múltiples)
    - Remueve caracteres especiales (* / // @ etc)
    - MANTIENE mayúsculas sostenidas
    - MANTIENE acentos
    
    Args:
        rec: Diccionario con datos crudos del API
    
    Returns:
        Diccionario normalizado y limpio
    """
    return {
        # Dimensiones: tipo_entidad
        "nivel_entidad": clean_field(rec.get("nivel_entidad", "")),
        
        # Dimensiones: locacion
        "departamento": clean_field(rec.get("departamento_entidad", "")),
        "municipio": clean_field(rec.get("municipio_entidad", "")),
        
        # Dimensiones: entidad
        "codigo_entidad": clean_field(rec.get("codigo_entidad_en_secop", "")),
        "nombre_entidad": clean_field(rec.get("nombre_de_la_entidad", "")),
        "nit_entidad": clean_field(rec.get("nit_de_la_entidad", "")),
        
        # Dimensiones: estado
        "estado": clean_field(rec.get("estado_del_proceso", "")),
        
        # Dimensiones: modalidad
        "modalidad": clean_field(rec.get("modalidad_de_contrataci_n", "")),
        
        # Dimensiones: tipo_contrato
        "tipo_contrato": clean_field(rec.get("tipo_de_contrato", "")),
        
        # Dimensiones: origen
        "origen": clean_field(rec.get("origen", "")),
        
        # Dimensiones: proveedor
        "tipo_documento_proveedor": clean_field(rec.get("tipo_documento_proveedor", "")),
        "documento_proveedor": clean_field(rec.get("documento_proveedor", "")),
        "nombre_razon_social_proveedor": clean_field(rec.get("nom_raz_social_contratista", "")),
        
        # Hechos: datos del contrato
        "objeto_contrato": clean_field(rec.get("objeto_a_contratar", "")),
        "objeto_proceso": clean_field(rec.get("objeto_del_proceso", "")),
        "numero_contrato": clean_field(rec.get("numero_del_contrato", "")),
        "numero_proceso": clean_field(rec.get("numero_de_proceso", "")),
        "valor_contrato": normalize_int(rec.get("valor_contrato")),
        "url_contrato": normalize_string(rec.get("url_contrato", "")),
        
        # Fechas
        "fecha_firma": parse_dt(rec.get("fecha_de_firma_del_contrato")),
        "fecha_inicio": parse_dt(rec.get("fecha_inicio_ejecuci_n")),
        "fecha_fin": parse_dt(rec.get("fecha_fin_ejecuci_n")),
        
        # Control de auditoría
        "created_at": parse_dt(rec.get(":created_at")),
    }
