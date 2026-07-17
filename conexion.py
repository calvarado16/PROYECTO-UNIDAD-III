import pandas as pd
from sqlalchemy import create_engine, text
from colorama import Fore, Style, init

init(autoreset=True)

def obtener_conexion(nombre_bd, username, password):
    try:
        host = 'localhost'
        port = '1521'
        sid = 'xe'

        print(f"{Fore.CYAN}Intentando conectar a la base de datos: {nombre_bd}...")

        connection_url = f"oracle+oracledb://{username}:{password}@{host}:{port}/{sid}"
        engine = create_engine(connection_url)
    
        with engine.connect() as conn:
            conn.execute(text("SELECT 1 FROM DUAL"))

        print(f"{Fore.GREEN}Conexión a '{nombre_bd}' exitosa.")
        return engine
    
    except Exception as e:
        print(f"{Fore.RED}Contraseña incorrecta o servidor no disponible para '{nombre_bd}'.")
        print(f"{Fore.RED}Detalle del error: {e}")  # Agregamos esto para que veas qué falla si pasa algo
        return None

def conexion_oltp(password):
    database = 'CX_VUELOS_BD'
    username = 'C##_VUELOS'
    engine = obtener_conexion(database, username, password) 
    return engine
    
def conexion_olap(password):
    database = 'DW_VUELOS'
    username = 'C##_DW_VUELOS'
    engine = obtener_conexion(database, username, password)
    return engine