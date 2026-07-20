"""
Módulo independiente de respaldo automático de la base de datos.

Se ejecuta por separado del servidor Flask (por ejemplo, como tarea
programada del sistema operativo) para que el respaldo no dependa
de que la aplicación web esté corriendo.

Uso manual:
    python backup/backup_bd.py
"""

import os
import sys
import subprocess
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config

CARPETA_BACKUPS = os.path.dirname(os.path.abspath(__file__))


def generar_respaldo():
    """
    Genera un respaldo de la base de datos usando mysqldump y lo
    guarda en /backup/AAAA-MM-DD/backup_HHMMSS.sql
    """
    ahora = datetime.now()
    carpeta_fecha = os.path.join(CARPETA_BACKUPS, ahora.strftime("%Y-%m-%d"))
    os.makedirs(carpeta_fecha, exist_ok=True)

    nombre_archivo = f"backup_{ahora.strftime('%H%M%S')}.sql"
    ruta_completa = os.path.join(carpeta_fecha, nombre_archivo)

    comando = [
        "mysqldump",
        f"--host={Config.DB_HOST}",
        f"--port={Config.DB_PORT}",
        f"--user={Config.DB_USER}",
        f"--password={Config.DB_PASSWORD}",
        Config.DB_NAME,
    ]

    try:
        with open(ruta_completa, "w", encoding="utf-8") as archivo_salida:
            resultado = subprocess.run(comando, stdout=archivo_salida, stderr=subprocess.PIPE)

        if resultado.returncode != 0:
            print("Error al generar el respaldo:")
            print(resultado.stderr.decode(errors="ignore"))
            os.remove(ruta_completa)
            return None

        print(f"Respaldo generado correctamente en: {ruta_completa}")
        return ruta_completa

    except FileNotFoundError:
        print("No se encontró 'mysqldump'. Verifica que MySQL esté instalado y en el PATH.")
        return None


if __name__ == "__main__":
    generar_respaldo()
