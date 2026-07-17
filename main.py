import pandas as pd
from colorama import Fore, Style, init

from conexion import conexion_oltp, conexion_olap
from extraer import extraccion
from transformacion import transformacion
from limpieza import limpiar_y_deduplicar

init(autoreset=True)


def mostrar_menu():
    print(f"\n{Fore.YELLOW}=== MENÚ PRINCIPAL - SISTEMA ETL ===")
    print("1. Ejecutar proceso ETL (Extracción -> Transformación -> Limpieza)")
    print("2. Seleccionar y ver una tabla del OLTP")
    print("3. Salir")
    return input(f"{Fore.BLUE}Seleccione una opción: ")


def main():
    print(f"{Fore.MAGENTA}=== INICIANDO SISTEMA ETL ===")

    engine_oltp = None
    engine_olap = None

    # Ambas bases usan la misma contraseña de Oracle 
    while engine_oltp is None or engine_olap is None:
        password = input("\nIngrese la contraseña de su usuario Oracle: ")
        print("-" * 60)

        engine_oltp = conexion_oltp(password)
        engine_olap = conexion_olap(password)

        if engine_oltp is None or engine_olap is None:
            print(f"\n{Fore.RED}FALTA DE INICIO: No se pudo conectar a una o ambas bases de datos.")
            print(f"{Fore.RED}Contraseña incorrecta o servidor inactivo. Inténtalo de nuevo.")
            print(f"{Fore.YELLOW}" + "=" * 60)
            engine_oltp = None
            engine_olap = None

    print(f"\n{Fore.CYAN}¡Éxito! Conexión con OLTP (C##_VUELOS) y OLAP (C##_DW_VUELOS) establecida correctamente.")

    while True:
        opcion = mostrar_menu()

        # ============================================================
        # OPCIÓN 1: PROCESO ETL COMPLETO
        # ============================================================
        if opcion == "1":
            try:
                # ---------------- PASO 1: EXTRACCIÓN ----------------
                resultado_extraccion = extraccion(engine_oltp)

                if resultado_extraccion is None:
                    print(f"\n{Fore.YELLOW}La extracción no devolvió datos (fue cancelada o regresó vacío).")
                    continue

                df_extraido, metadata = resultado_extraccion

                print(f"\n{Fore.GREEN}=== EXTRACCIÓN COMPLETADA CON ÉXITO ===")
                print(f"Filas obtenidas: {df_extraido.shape[0]} | Columnas obtenidas: {df_extraido.shape[1]}")
                print(f"{Fore.BLUE}Metadatos de la extracción: {metadata}")

                # ---------------- PASO 2: TRANSFORMACIÓN ----------------
                resultado_transformacion = transformacion(df_extraido, metadata, engine_olap)

                if resultado_transformacion is None or resultado_transformacion[0] is None:
                    print(f"\n{Fore.YELLOW}La transformación no pudo completarse. Proceso ETL detenido.")
                    continue

                df_transformado, metadata = resultado_transformacion

                # ---------------- PASO 3: LIMPIEZA / DEDUPLICACIÓN ----------------
                tabla_destino = metadata.get("tabla_destino")
                df_limpio = limpiar_y_deduplicar(df_transformado, tabla_destino, engine_olap)

                if df_limpio is None:
                    print(f"\n{Fore.RED}La etapa de limpieza falló. Proceso ETL detenido.")
                    continue

                if df_limpio.empty:
                    print(f"\n{Fore.YELLOW}No hay registros nuevos que cargar hacia '{tabla_destino}'.")
                    continue

                print(f"\n{Fore.GREEN}=== DATOS LISTOS PARA LA ETAPA DE CARGA ===")
                print(f"Tabla destino: {tabla_destino}")
                print(f"Registros listos para insertar: {len(df_limpio)}")
                print(df_limpio.head())

            except Exception as e:
                print(f"{Fore.RED}\nError inesperado durante el proceso ETL: {e}")

        # ============================================================
        # OPCIÓN 2: VISOR DE TABLAS OLTP (para pruebas rápidas)
        # ============================================================
        elif opcion == "2":
            tabla = input("\nIngrese el nombre de la tabla a consultar: ").upper()
            try:
                query = f"SELECT * FROM {tabla}"
                df = pd.read_sql(query, engine_oltp)

                if df.empty:
                    print(f"{Fore.YELLOW}\nLa tabla '{tabla}' existe pero no tiene datos registrados.")
                else:
                    print(f"\n{Fore.GREEN}=== REGISTROS DE LA TABLA: {tabla} ===")
                    print(df)

            except Exception as e:
                print(f"{Fore.RED}\nError al intentar leer la tabla '{tabla}'.")
                print(f"{Fore.YELLOW}Tips: Asegúrate de que la tabla exista en tu usuario y esté bien escrita.")
                print(f"{Fore.RED}Detalle: {e}")

        elif opcion == "3":
            print(f"\n{Fore.GREEN}Cerrando el sistema. ¡Éxito!")
            break
        else:
            print(f"{Fore.RED}\nOpción inválida. Por favor, selecciona 1, 2 o 3.")


if __name__ == "__main__":
    main()