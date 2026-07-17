import pandas as pd
from colorama import Fore, Style, init
from limpieza import obtener_pks_oracle  

init(autoreset=True)


def obtener_tablas_destino(engine_olap):
    """Consulta el diccionario de datos del Data Warehouse (OLAP) para el Requisito 6."""
    query = "SELECT table_name FROM user_tables ORDER BY table_name"
    tablas_df = pd.read_sql(query, engine_olap)
    tablas_df.columns = [col.upper() for col in tablas_df.columns]
    return tablas_df['TABLE_NAME'].tolist()


def transformacion(df_extraido, metadata, engine_olap):
    """
    Ejecuta la etapa de Transformación/Conversión del ETL
    cumpliendo los puntos 1, 6, 8, 9, 10 y 12 de la guía de la UNAH.
    """
    print(f"\n{Fore.CYAN}==============================================================")
    print(f"{Fore.CYAN}          PASO 2: ETAPA DE TRANSFORMACIÓN (CONVERSIÓN)        ")
    print(f"{Fore.CYAN}==============================================================")

    # Validar si la etapa previa heredó datos correctos
    if df_extraido is None or df_extraido.empty:
        print(f"{Fore.RED}\n==============================================================")
        print(f"{Fore.RED}[FALLO EN ETAPA DE TRANSFORMACIÓN]: No se pueden transformar los datos.")
        print(f"{Fore.RED}Motivo del fallo: El DataFrame recibido está vacío o la extracción previa falló.")
        print(f"{Fore.RED}==============================================================")
        return None, None

    # Estandarizamos las columnas a mayúsculas para evitar conflictos con Oracle
    df_transformado = df_extraido.copy()
    df_transformado.columns = [str(col).upper() for col in df_transformado.columns]

    # Requisito 9: registro de columnas que SÍ pasaron por alguna conversión (8.a, 8.b, 8.c, 8.d)
    campos_convertidos = set()

    # =====================================================================
    # SELECCIONAR LA TABLA DESTINO EXISTENTE EN EL DATA WAREHOUSE
    # =====================================================================
    try:
        tablas_dw = obtener_tablas_destino(engine_olap)
        if not tablas_dw:
            print(f"{Fore.RED}\n[FALLO EN ETAPA DE TRANSFORMACIÓN]: No se encontraron tablas estructuradas en el DW destino.")
            return None, None

        print(f"\n{Fore.MAGENTA}Tablas de destino existentes en el Data Warehouse (OLAP):")
        for i, tabla in enumerate(tablas_dw, 1):
            print(f"{Fore.WHITE}{i}. {tabla}")

        while True:
            idx_destino = input(f"\n{Fore.CYAN}Selecciona el número de la tabla destino (OLAP): {Style.RESET_ALL}").strip()
            if idx_destino.isdigit() and 1 <= int(idx_destino) <= len(tablas_dw):
                tabla_destino = tablas_dw[int(idx_destino) - 1]
                break
            print(f"{Fore.RED}Selección inválida. Elige un número de la lista.")

    except Exception as e_tablas:
        print(f"\n{Fore.RED}==============================================================")
        print(f"{Fore.RED}[FALLO EN ETAPA DE TRANSFORMACIÓN]: Error de conexión al consultar el Data Warehouse.")
        print(f"{Fore.RED}Motivo del fallo: {e_tablas}")
        print(f"{Fore.RED}==============================================================")
        return None, None

    # =====================================================================
    # Detectar la PK de la tabla destino 
    # =====================================================================
    pks_requeridas = obtener_pks_oracle(engine_olap, tabla_destino)

    if not pks_requeridas:
        print(f"{Fore.YELLOW}[ADVERTENCIA]: No se detectó llave primaria para '{tabla_destino}'.")
        print(f"{Fore.YELLOW}La etapa de limpieza (Requisito 11) no podrá filtrar duplicados para esta tabla.")
    else:
        pks_faltantes = [pk for pk in pks_requeridas if pk not in df_transformado.columns]
        if pks_faltantes:
            print(f"\n{Fore.RED}==============================================================")
            print(f"{Fore.RED}[FALLO EN ETAPA DE TRANSFORMACIÓN]: Faltan campos clave para la tabla destino '{tabla_destino}'.")
            print(f"{Fore.RED}La(s) llave(s) primaria(s) requerida(s) no fueron incluidas en la extracción: {pks_faltantes}")
            print(f"{Fore.RED}Sugerencia: Regresa a la etapa de extracción y selecciona también estos campos.")
            print(f"{Fore.RED}==============================================================")
            return None, None
        print(f"{Fore.BLUE}[INFO]: Llave(s) primaria(s) de destino detectada(s): {pks_requeridas}")

    # =====================================================================
    # MENÚ INTERACTIVO DE OPERACIONES DE CONVERSIÓN
    # =====================================================================
    while True:
        columnas_actuales = df_transformado.columns.tolist()

        print(f"\n{Fore.MAGENTA}--- Columnas disponibles en tus datos actuales ---")
        for i, col in enumerate(columnas_actuales, 1):
            es_pk = f"{Fore.YELLOW}[PK]{Style.RESET_ALL}" if col in pks_requeridas else ""
            marca = f"{Fore.GREEN}[transformado]{Style.RESET_ALL}" if col in campos_convertidos else ""
            print(f" {i}. {col} {es_pk} {marca}")

        print(f"\n{Fore.YELLOW}Menú de Operaciones de Conversión ")
        print("1. Convertir el valor de un campo a MINÚSCULA ")
        print("2. Convertir el valor de un campo a MAYÚSCULA ")
        print("3. Extraer partes de un campo FECHA/HORA (Mes, Día, Año o Hora) ")
        print("4. CONCATENAR el valor de un campo con otro valor estático ")
        print("5. Guardar cambios y finalizar etapa de transformación")

        opcion = input(f"\n{Fore.CYAN}Selecciona una regla de conversión (1-5): {Style.RESET_ALL}").strip()

        if opcion == '5':
            if not campos_convertidos:
                print(f"{Fore.RED}\nNo se ha aplicado ninguna transformación todavía.")
                print(f"{Fore.RED}El Requisito 9 exige que el data destination reciba únicamente")
                print(f"{Fore.RED}los campos que pasaron por el data conversion. Aplica al menos una regla antes de continuar.")
                continue
            break

        if opcion in ['1', '2', '3', '4']:
            col_idx = input(f"{Fore.CYAN}Escribe el número de la columna que deseas transformar: {Style.RESET_ALL}").strip()
            if not (col_idx.isdigit() and 1 <= int(col_idx) <= len(columnas_actuales)):
                print(f"{Fore.RED}Número de columna inválido.")
                continue

            col_nombre = columnas_actuales[int(col_idx) - 1]

            try:
                # -------------------------------------------------------------
                # Convertir a minúsculas
                # -------------------------------------------------------------
                if opcion == '1':
                    df_transformado[col_nombre] = df_transformado[col_nombre].astype(str).str.lower()
                    campos_convertidos.add(col_nombre)
                    print(f"{Fore.GREEN}¡Éxito! Valores de '{col_nombre}' convertidos a minúsculas.")

                # -------------------------------------------------------------
                # Convertir a mayúsculas
                # -------------------------------------------------------------
                elif opcion == '2':
                    df_transformado[col_nombre] = df_transformado[col_nombre].astype(str).str.upper()
                    campos_convertidos.add(col_nombre)
                    print(f"{Fore.GREEN}¡Éxito! Valores de '{col_nombre}' convertidos a mayúsculas.")

                # -------------------------------------------------------------
                # Extraer partes de Fecha / Hora
                # -------------------------------------------------------------
                elif opcion == '3':
                    df_transformado[col_nombre] = pd.to_datetime(df_transformado[col_nombre], errors='coerce')

                    print(f"\n{Fore.MAGENTA}¿Qué elemento específico de la fecha deseas extraer?")
                    print("1. Año (Anio)\n2. Mes\n3. Día\n4. Hora")
                    sub_opcion = input(f"{Fore.CYAN}Selecciona una opción (1-4): {Style.RESET_ALL}").strip()

                    if sub_opcion == '1':
                        df_transformado[col_nombre] = df_transformado[col_nombre].dt.year
                        campos_convertidos.add(col_nombre)
                        print(f"{Fore.GREEN}¡Éxito! Se extrajo el AÑO en la columna '{col_nombre}'.")
                    elif sub_opcion == '2':
                        df_transformado[col_nombre] = df_transformado[col_nombre].dt.month
                        campos_convertidos.add(col_nombre)
                        print(f"{Fore.GREEN}¡Éxito! Se extrajo el MES en la columna '{col_nombre}'.")
                    elif sub_opcion == '3':
                        df_transformado[col_nombre] = df_transformado[col_nombre].dt.day
                        campos_convertidos.add(col_nombre)
                        print(f"{Fore.GREEN}¡Éxito! Se extrajo el DÍA en la columna '{col_nombre}'.")
                    elif sub_opcion == '4':
                        df_transformado[col_nombre] = df_transformado[col_nombre].dt.hour
                        campos_convertidos.add(col_nombre)
                        print(f"{Fore.GREEN}¡Éxito! Se extrajo la HORA en la columna '{col_nombre}'.")
                    else:
                        print(f"{Fore.RED}Opción de fecha no válida. No se aplicó ningún cambio.")

                # -------------------------------------------------------------
                # Concatenar con otro valor
                # -------------------------------------------------------------
                elif opcion == '4':
                    valor_fijo = input(f"{Fore.CYAN}Ingresa la cadena de texto/valor estático a concatenar: {Style.RESET_ALL}")
                    print("¿Dónde deseas ubicar el texto estático?")
                    print("1. Al inicio (Como prefijo)\n2. Al final (Como sufijo)")
                    ubicacion = input(f"{Fore.CYAN}Selección (1-2): {Style.RESET_ALL}").strip()

                    if ubicacion == '1':
                        df_transformado[col_nombre] = valor_fijo + df_transformado[col_nombre].astype(str)
                    else:
                        df_transformado[col_nombre] = df_transformado[col_nombre].astype(str) + valor_fijo

                    campos_convertidos.add(col_nombre)
                    print(f"{Fore.GREEN}¡Éxito! Concatenación aplicada correctamente sobre '{col_nombre}'.")

            except Exception as error_conversion:
                print(f"\n{Fore.RED}==============================================================")
                print(f"{Fore.RED}[FALLO EN ETAPA DE TRANSFORMACIÓN]: Error al aplicar regla sobre '{col_nombre}'.")
                print(f"{Fore.RED}Motivo del fallo: {error_conversion}")
                print(f"{Fore.RED}Sugerencia: Verifica que el tipo de datos sea compatible con la conversión elegida.")
                print(f"{Fore.RED}==============================================================")

        else:
            print(f"{Fore.RED}Opción de menú inválida. Intenta del 1 al 5.")

    # =====================================================================
    # Recibe los campos transformados y los PKs requeridos para preparar el DataFrame final
    # =====================================================================
    campos_finales = list(campos_convertidos) + [
        pk for pk in pks_requeridas if pk in df_transformado.columns and pk not in campos_convertidos
    ]

    if not campos_finales:
        print(f"{Fore.RED}\n[FALLO EN ETAPA DE TRANSFORMACIÓN]: No hay campos transformados para enviar al destino.")
        return None, None

    df_final = df_transformado[campos_finales].copy()

    # Registramos en metadata los cambios finales para heredar 
    metadata["tabla_destino"] = tabla_destino
    metadata["campos_transformados"] = list(campos_convertidos)
    metadata["pks_destino"] = pks_requeridas

    # Mensaje de éxito local al culminar la transformación libre de errores
    print(f"\n{Fore.GREEN}[ÉXITO EN TRANSFORMACIÓN]: Procesamiento de datos concluido.")
    print(f"{Fore.GREEN}Destino configurado: Tabla '{tabla_destino}' en el Data Warehouse.")
    print(f"{Fore.GREEN}Campos transformados (Requisito 9): {list(campos_convertidos)}")
    if pks_requeridas:
        print(f"{Fore.GREEN}PK incluida para control de duplicados (Requisito 11): {pks_requeridas}")
    print(f"{Fore.MAGENTA}Vista previa del DataFrame listo para la etapa de limpieza (Head):")
    print(df_final.head(3))

    return df_final, metadata