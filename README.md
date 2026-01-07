# ETL Contratación Pública SECOP

Repositorio con la finalidad de desarrollar una ETL de contratación pública del SECOP.

## Configuración

### Variables de Entorno

La aplicación requiere que configures las siguientes variables de entorno:

#### Variables Requeridas
- **SOC_APP_TOKEN**: Token de aplicación para acceder al API SECOP
- **DATABASE_URL**: URL de conexión a la base de datos PostgreSQL (formato: `postgresql://usuario:contraseña@host:puerto/base_datos`)

#### Variables Opcionales
- **PAGE_SIZE**: Tamaño de página para consultas al API (default: 10000)
- **BATCH_SIZE**: Tamaño de lote para inserciones en BD (default: 1000)
- **INITIAL_DATE**: Fecha inicial de sincronización (default: 2025-01-01T00:00:00)
- **MAX_RETRIES**: Número máximo de reintentos (default: 3)
- **INITIAL_RETRY_DELAY**: Delay inicial en segundos para reintentos (default: 1.0)
- **API_REQUEST_TIMEOUT**: Timeout en segundos para peticiones API (default: 60)
- **MAX_PAGES_PER_RUN**: Máximo de páginas por ejecución, 0=sin límite (default: 0)
- **SLEEP_BETWEEN_PAGES**: Espera en segundos entre peticiones (default: 0.2)