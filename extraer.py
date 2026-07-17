import pandas as pd
from colorama import Fore, Style, init

init(autoreset=True)

# Obtiene la lista de tablas disponibles en la base de datos OLTP 
def obtener_tablas(engine_oltp):

    query_tables = "SELECT table_name FROM user_tables"
    tablas_df = pd.read_sql(query_tables, engine_oltp)
    tablas_df.columns = [col.upper() for col in tablas_df.columns]
    return tablas_df['TABLE_NAME'].tolist()

# Obtiene la lista de columnas de una tabla específica.
def obtener_columnas_tabla(engine_oltp, tabla):

    query_columns = f"SELECT column_name FROM user_tab_columns WHERE table_name = '{tabla.upper()}'"
    columnas_df = pd.read_sql(query_columns, engine_oltp)
    columnas_df.columns = [col.upper() for col in columnas_df.columns]
    return columnas_df['COLUMN_NAME'].tolist()


def extraccion(engine_oltp):
    print(f"\n{Fore.CYAN}==============================================================")
    print(f"{Fore.CYAN}            PASO 1: EXTRACCIÓN DE LOS DATOS           ")
    print(f"{Fore.CYAN}==============================================================")

    while True:
        print(f"\n{Fore.MAGENTA}Opciones para extraer los datos: ")
        print("1. Seleccionar una tabla de la base de datos")
        print("2. Ingresar una consulta SQL personalizada")
        print("3. Salir")

        opcion = input(f"\n{Fore.CYAN}Selecciona una opción: {Style.RESET_ALL}").strip()

        # opcion 1: seleccionar tabla y campos
        if opcion == '1':
            while True:
                try:
                    lista_tablas = obtener_tablas(engine_oltp)

                    if not lista_tablas:
                        print(f"{Fore.RED}No se encontraron tablas disponibles en la base de datos.")
                        break

                    print(f"\n{Fore.YELLOW}0. Volver al Menú Principal")
                    volver = input(f"Presiona {Fore.YELLOW}0{Style.RESET_ALL} para volver, o cualquier otra tecla para continuar: ")
                    if volver == '0':
                        break

                    print(f"\n{Fore.MAGENTA}Tablas disponibles en Oracle (OLTP):")
                    for i, tabla in enumerate(lista_tablas, 1):
                        print(f"{Fore.WHITE}{i}. {tabla}")

                    while True:
                        entrada = input(f"\n{Fore.CYAN}Escribe el número de la tabla: {Style.RESET_ALL}").strip()
                        if entrada.isdigit() and 1 <= int(entrada) <= len(lista_tablas):
                            tabla_seleccionada = lista_tablas[int(entrada) - 1]
                            try:
                                query_cols = f"SELECT * FROM {tabla_seleccionada.upper()}"
                                columnas = pd.read_sql(query_cols, engine_oltp).columns.tolist()
                                break
                            except Exception as e:
                                print(f"{Fore.RED}Error al leer columnas de la tabla: {e}")
                        else:
                            print(f"{Fore.RED}Número inválido.")

                    print(f"\nCampos disponibles en '{Fore.GREEN}{tabla_seleccionada}{Style.RESET_ALL}':")
                    for i, col in enumerate(columnas, 1):
                        print(f"{i}. {col}")

                    while True:
                        entrada_campos = input(f"\n{Fore.CYAN}Escribe los números de los campos (separados por coma) o '*' para todos: {Style.RESET_ALL}").strip()
                        if entrada_campos == '*':
                            campos_validados = '*'
                            campos_lista = columnas.copy()
                            break

                        numeros = [n.strip() for n in entrada_campos.split(',')]
                        todos_validos = all(n.isdigit() and 1 <= int(n) <= len(columnas) for n in numeros)

                        if todos_validos:
                            campos_lista = [columnas[int(n) - 1] for n in numeros]
                            campos_validados = ", ".join(campos_lista)
                            break
                        else:
                            print(f"{Fore.RED}Números inválidos.")

                    try:
                        query_final = f"SELECT {campos_validados} FROM {tabla_seleccionada.upper()}"
                        df = pd.read_sql(query_final, engine_oltp)
                        print(f"\n{Fore.GREEN}Datos extraídos exitosamente. Cantidad de registros: {len(df)}")
                        print(f"\n{Fore.MAGENTA}Vista previa de los últimos registros (Tail):")
                        print(df.tail())
                        
                        metadata = {
                            "origen": "tabla",
                            "tabla": tabla_seleccionada,
                            "campos": campos_lista
                        }
                        return df, metadata
                    except Exception as e:
                        print(f"{Fore.RED}Error al ejecutar query final: {e}")

                except Exception as e:
                    print(f"{Fore.RED}Error general en extracción: {e}")
                    break  

        # opcion 2: consulta personalizada sql
        elif opcion == '2':
            while True:
                try:
                    lista_tablas = obtener_tablas(engine_oltp)
                except Exception as e:
                    print(f"{Fore.RED}Error al consultar las tablas del sistema: {e}")
                    break

                if not lista_tablas:
                    print(f"{Fore.RED}No se encontraron tablas disponibles en la base de datos.")
                    break

                print(f"\n{Fore.CYAN}==============================================================")
                print(f"{Fore.CYAN}            CONSULTA SQL PERSONALIZADA            ")
                print(f"{Fore.CYAN}==============================================================")
                print(f"{Fore.YELLOW}0. Volver al Menú Principal")

                volver = input(f"\nSi deseas volver presiona {Fore.YELLOW}0{Style.RESET_ALL}, de lo contrario presiona cualquier tecla: ")
                if volver == '0':
                    break

                print(f"\n{Fore.MAGENTA}Tablas disponibles con sus campos:")
                for tabla in lista_tablas:
                    try:
                        lista_campos = ", ".join(obtener_columnas_tabla(engine_oltp, tabla))
                        print(f"\n {Fore.GREEN}TABLA: {tabla}{Style.RESET_ALL} -> CAMPOS: {lista_campos}")
                    except Exception as e:
                        print(f"{Fore.RED}Error al leer columnas de la tabla {tabla}: {e}")

                query = input(f"\n{Fore.CYAN}Introduce tu consulta SQL: {Style.RESET_ALL}").strip()
                if not query:
                    continue

                try:
                    df = pd.read_sql(query, engine_oltp)
                    if not df.empty:
                        print(f"\n{Fore.GREEN}Datos extraídos exitosamente. Registros obtenidos: {len(df)}")
                        print(f"\n{Fore.MAGENTA}Vista previa de los últimos registros (Tail):")
                        print(df.tail())
                        
                        metadata = {
                            "origen": "consulta_sql",
                            "query": query
                        }
                        return df, metadata
                    else:
                        print(f"\n{Fore.YELLOW}La consulta no devolvió resultados.")
                except Exception as e:
                    print(f"\n{Fore.RED}Error al ejecutar la consulta SQL. Verifica la sintaxis, nombres de tablas o campos.")
                    print(f"{Fore.RED}Detalle técnico: {e}")

        # Opcion 3: Salir
        elif opcion == '3':
            break

        else:
            print(f"{Fore.RED}Opción inválida, intenta de nuevo.")