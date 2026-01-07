"""
Configuración central de la aplicación.
Carga desde variables de entorno (.env)
"""
import os
from dotenv import load_dotenv

# Cargar .env
load_dotenv()

# ============= API SECOP =============
API_URL = "https://www.datos.gov.co/api/v3/views/rpmr-utcd/query.json"
APP_TOKEN = os.getenv("SOC_APP_TOKEN")
if not APP_TOKEN:
    raise ValueError("La variable de entorno 'SOC_APP_TOKEN' es requerida pero no está definida")
PAGE_SIZE = int(os.getenv("PAGE_SIZE", 10000))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", 1000))

# ============= BASE DE DATOS =============
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("La variable de entorno 'DATABASE_URL' es requerida pero no está definida")

# ============= SINCRONIZACIÓN =============
INITIAL_DATE = os.getenv("INITIAL_DATE", "2025-01-01T00:00:00")
MAX_RETRIES = int(os.getenv("MAX_RETRIES", 3))
INITIAL_RETRY_DELAY = float(os.getenv("INITIAL_RETRY_DELAY", 1.0))
API_REQUEST_TIMEOUT = int(os.getenv("API_REQUEST_TIMEOUT", 60))

# ============= PAGINACIÓN =============
MAX_PAGES_PER_RUN = int(os.getenv("MAX_PAGES_PER_RUN", 0))
SLEEP_BETWEEN_PAGES = float(os.getenv("SLEEP_BETWEEN_PAGES", 0.2))
