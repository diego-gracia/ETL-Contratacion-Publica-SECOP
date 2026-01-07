"""
Punto de entrada principal.
Ejecuta la sincronización de contratos SECOP.
"""
import sys
from database import get_connection, init_database
from sync import sync_secop_contratos


def main():
    """Punto de entrada de la aplicación."""
    print("Iniciando sincronización de SECOP...\n")
    
    try:
        # Conectar a BD
        conn = get_connection()
        print(f"Conectado a base de datos\n")
        
        # Inicializar schema si no existe
        print("Inicializando schema de base de datos...")
        init_database(conn)
        print()
        
        # Ejecutar sincronización
        total = sync_secop_contratos(conn)
        
        print(f"\nProceso finalizado exitosamente!")
        
    except Exception as e:
        print(f"\nError fatal: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        if 'conn' in locals():
            conn.close()
            print("Conexión cerrada")


if __name__ == "__main__":
    main()

