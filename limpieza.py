import pandas as pd
from sqlalchemy import text
from colorama import Fore, Style, init

init(autoreset=True)


def obtener_pks_oracle(engine_olap, tabla_destino):
    """
    Consulta el diccionario de datos de Oracle para descubrir dinámicamente
    las Llaves Primarias (PK) de la tabla destino en el Data Warehouse.
    """
    query = """
        SELECT cols.column_name
        FROM user_constraints cons
        JOIN user_cons_columns cols ON cons.constraint_name = cols.constraint_name
        WHERE cons.constraint_type = 'P'
          AND cons.table_name = :tabla
        ORDER BY cols.position
    """
    try:
        with engine_olap.connect() as conn:
            result = conn.execute(text(query), {"tabla": tabla_destino.upper()})
            pks = [row[0].upper() for row in result.fetchall()]
            return pks
    except Exception as e:
        print(f"{Fore.RED}[ERROR] No se pudieron leer las PKs de Oracle: {e}")
        return []


def limpiar_y_deduplicar(df_transformado, tabla_destino, engine_olap):
    """
    REQUISITO 11: Compara los datos nuevos con lo que ya existe en Oracle.
    Filtra y deja pasar ÚNICAMENTE lo que no ha sido cargado.
    """
    print(f"\n{Fore.CYAN}==============================================================")
    print(f"{Fore.CYAN}       PASO 3: LIMPIEZA Y DETECCIÓN DE DUPLICADOS (REQ. 11)   ")
    print(f"{Fore.CYAN}==============================================================")

    if df_transformado is None or df_transformado.empty:
        print(f"{Fore.RED}No hay datos para procesar en la limpieza.")
        return None

    # Identificar las Llaves Primarias en el Data Warehouse (Ej: ID_VUELO, NIF)
    pks_destino = obtener_pks_oracle(engine_olap, tabla_destino)

    if not pks_destino:
        print(f"{Fore.YELLOW}[ADVERTENCIA]: No se detectaron PKs en la tabla '{tabla_destino}'.")
        print(f"{Fore.YELLOW}Se procederá con una carga completa (asumiendo que todo es nuevo).")
        return df_transformado

    print(f"{Fore.BLUE}[INFO]: Llaves Primarias detectadas en Oracle: {pks_destino}")

    # Verificar que las columnas PK existan en el DataFrame transformado
    pks_en_df = [col for col in pks_destino if col in df_transformado.columns]

    if not pks_en_df:
        print(f"{Fore.RED}[ERROR]: Las llaves primarias {pks_destino} no se encuentran en tus columnas transformadas.")
        print(f"{Fore.RED}Asegúrate de que el DataFrame tenga los nombres correctos de las PK.")
        return df_transformado

    # Traer los registros que YA existen en el Data Warehouse (Solo descargamos las PKs para no saturar la memoria)
    columnas_pk_str = ", ".join(pks_en_df)
    query_existentes = f"SELECT {columnas_pk_str} FROM {tabla_destino.upper()}"

    try:
        with engine_olap.connect() as conn:
            df_existentes = pd.read_sql(query_existentes, conn)
            # Asegurar mayúsculas
            df_existentes.columns = [col.upper() for col in df_existentes.columns]
    except Exception as e:
        print(f"{Fore.RED}[ERROR] Falló la consulta de datos existentes en el DW: {e}")
        return None

    # Si el DW está completamente vacío, todo el dataframe actual es nuevo
    if df_existentes.empty:
        print(f"{Fore.GREEN}[INFO]: La tabla destino '{tabla_destino}' está vacía. Todos los registros son nuevos.")
        return df_transformado

    # ALGORITMO DE FILTRADO: Left Merge con indicador
    total_antes = len(df_transformado)

    df_intermedio = pd.merge(
        df_transformado,
        df_existentes,
        on=pks_en_df,
        how='left',
        indicator=True
    )

    # left_only significa que la fila existía en tus datos nuevos pero NO en la base de datos
    df_limpio = df_intermedio[df_intermedio['_merge'] == 'left_only'].drop(columns=['_merge'])
    total_ahora = len(df_limpio)
    duplicados_omitidos = total_antes - total_ahora

    # Reporte de resultados en consola
    if total_ahora == 0:
        print(f"{Fore.YELLOW}[AVISO]: Todos los registros ya existen en el Data Warehouse.")
        print(f"{Fore.YELLOW}Se omitieron {duplicados_omitidos} filas. No hay nada nuevo que cargar.")
        return pd.DataFrame(columns=df_transformado.columns)
    else:
        print(f"{Fore.GREEN}[ÉXITO]: Limpieza completada.")
        print(f"{Fore.GREEN} -> Registros nuevos a insertar: {total_ahora}")
        print(f"{Fore.YELLOW} -> Registros antiguos omitidos (Ya existentes en DW): {duplicados_omitidos}")
        return df_limpio