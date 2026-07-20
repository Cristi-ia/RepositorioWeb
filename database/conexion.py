"""
Módulo de conexión a la base de datos.

Centraliza la creación de conexiones MySQL usando mysql-connector-python.
Se usa una función simple (en vez de un pool complejo) para mantener el
proyecto fácil de entender y explicar.
"""

import mysql.connector
from mysql.connector import Error
from config import Config


def obtener_conexion():
    """
    Crea y retorna una nueva conexión a la base de datos MySQL.
    Lanza mysql.connector.Error si la conexión falla; quien llame
    esta función debe manejar el error (try/except) y mostrar un
    mensaje amigable al usuario.
    """
    conexion = mysql.connector.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        charset="utf8mb4",
        autocommit=False,
    )
    return conexion


def ejecutar_consulta(query, parametros=None, obtener_uno=False, obtener_todos=False, commit=False):
    """
    Función auxiliar genérica para ejecutar consultas SQL con manejo
    centralizado de errores y cierre de recursos.

    - query: sentencia SQL con placeholders %s (consulta preparada)
    - parametros: tupla con los valores para la consulta
    - obtener_uno: retorna un solo registro (dict) o None
    - obtener_todos: retorna una lista de registros (dict)
    - commit: confirma la transacción (para INSERT/UPDATE/DELETE)

    Retorna: (resultado, error) -> error es None si todo salió bien.
    """
    conexion = None
    cursor = None
    resultado = None
    error = None

    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(query, parametros or ())

        if commit:
            conexion.commit()
            resultado = cursor.lastrowid if cursor.lastrowid else cursor.rowcount
        elif obtener_uno:
            resultado = cursor.fetchone()
        elif obtener_todos:
            resultado = cursor.fetchall()

    except Error as e:
        if conexion:
            conexion.rollback()
        error = str(e)
    finally:
        if cursor:
            cursor.close()
        if conexion and conexion.is_connected():
            conexion.close()

    return resultado, error
