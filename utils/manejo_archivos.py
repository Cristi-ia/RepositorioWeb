"""
Manejo seguro de archivos: nombres únicos y organización por materia.
"""

import os
import uuid
from datetime import datetime
from werkzeug.utils import secure_filename
from config import Config


def generar_nombre_unico(nombre_original):
    """
    Genera un nombre de archivo único usando UUID4, conservando la
    extensión original. Esto evita colisiones y evita exponer el
    nombre real del archivo en el sistema de carpetas.
    """
    extension = nombre_original.rsplit(".", 1)[1].lower()
    nombre_seguro = secure_filename(nombre_original)  # sanitiza igualmente
    nombre_unico = f"{uuid.uuid4().hex}.{extension}"
    return nombre_unico, nombre_seguro


def obtener_ruta_carpeta_materia(id_materia):
    """
    Retorna (y crea si no existe) la ruta de la carpeta de uploads
    correspondiente a una materia específica.
    """
    ruta = os.path.join(Config.UPLOAD_FOLDER, str(id_materia))
    os.makedirs(ruta, exist_ok=True)
    return ruta


def guardar_archivo(archivo_flask, id_materia):
    """
    Guarda el archivo en disco dentro de /uploads/<id_materia>/ con
    un nombre único, y retorna los datos necesarios para insertarlo
    en la base de datos.
    """
    nombre_unico, nombre_original_seguro = generar_nombre_unico(archivo_flask.filename)
    carpeta_materia = obtener_ruta_carpeta_materia(id_materia)
    ruta_completa = os.path.join(carpeta_materia, nombre_unico)

    archivo_flask.save(ruta_completa)
    tamano_bytes = os.path.getsize(ruta_completa)

    ruta_relativa = os.path.join(str(id_materia), nombre_unico)

    return {
        "nombre_archivo_original": nombre_original_seguro,
        "nombre_archivo_sistema": nombre_unico,
        "extension": nombre_unico.rsplit(".", 1)[1].lower(),
        "tamano_bytes": tamano_bytes,
        "ruta_almacenamiento": ruta_relativa,
    }


def eliminar_archivo_fisico(ruta_relativa):
    """Elimina el archivo físico del disco. Retorna True/False según el resultado."""
    ruta_completa = os.path.join(Config.UPLOAD_FOLDER, ruta_relativa)
    try:
        if os.path.exists(ruta_completa):
            os.remove(ruta_completa)
        return True
    except OSError:
        return False


def formatear_tamano(tamano_bytes):
    """Convierte bytes a una unidad legible (KB, MB) para mostrar en la interfaz."""
    for unidad in ["B", "KB", "MB", "GB"]:
        if tamano_bytes < 1024:
            return f"{tamano_bytes:.1f} {unidad}"
        tamano_bytes /= 1024
    return f"{tamano_bytes:.1f} TB"
