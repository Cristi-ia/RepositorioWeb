"""
Validación de formularios y de archivos subidos.
"""

import re
import mimetypes
from config import Config


def validar_email(email):
    patron = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return bool(re.match(patron, email or ""))


def validar_password(password):
    """Requiere mínimo 6 caracteres. Se mantiene simple a propósito."""
    return bool(password) and len(password) >= 6


def validar_texto_no_vacio(texto, longitud_maxima=None):
    if not texto or not texto.strip():
        return False
    if longitud_maxima and len(texto) > longitud_maxima:
        return False
    return True


def obtener_extension(nombre_archivo):
    if "." not in nombre_archivo:
        return ""
    return nombre_archivo.rsplit(".", 1)[1].lower()


def extension_permitida(nombre_archivo):
    extension = obtener_extension(nombre_archivo)
    return extension in Config.EXTENSIONES_PERMITIDAS


def mime_coincide_con_extension(archivo_flask, extension):
    """
    Validación adicional: compara el tipo MIME detectado con el
    esperado para la extensión declarada, para evitar que alguien
    disfrace un archivo malicioso con una extensión permitida.
    """
    mime_detectado = archivo_flask.mimetype
    mimes_esperados = Config.MIME_PERMITIDOS.get(extension, [])
    return mime_detectado in mimes_esperados


def validar_tamano_archivo(archivo_flask, tamano_maximo):
    archivo_flask.seek(0, 2)  # mover el puntero al final del archivo
    tamano = archivo_flask.tell()
    archivo_flask.seek(0)  # regresar el puntero al inicio
    return tamano <= tamano_maximo, tamano
