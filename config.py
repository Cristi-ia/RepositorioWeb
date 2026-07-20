"""
Configuración central de la aplicación.

Todas las credenciales y valores sensibles se leen desde variables
de entorno (archivo .env) usando python-dotenv, en vez de dejarlas
escritas directamente en el código.
"""

import os
from dotenv import load_dotenv

load_dotenv()  # Carga las variables definidas en el archivo .env


class Config:
    # Seguridad de Flask
    SECRET_KEY = os.getenv("SECRET_KEY", "cambia-esta-clave-en-produccion")

    # Base de datos
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", 3306))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "repositorio_academico")

    # Archivos subidos
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
    MAX_CONTENT_LENGTH = 20 * 1024 * 1024  # Límite: 20 MB por archivo

    EXTENSIONES_PERMITIDAS = {
        "pdf", "doc", "docx", "xls", "xlsx",
        "ppt", "pptx", "png", "jpg", "jpeg", "gif", "txt",
    }

    # Tipos MIME esperados por extensión (validación adicional de contenido real)
    MIME_PERMITIDOS = {
        "pdf": ["application/pdf"],
        "doc": ["application/msword"],
        "docx": ["application/vnd.openxmlformats-officedocument.wordprocessingml.document"],
        "xls": ["application/vnd.ms-excel"],
        "xlsx": ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"],
        "ppt": ["application/vnd.ms-powerpoint"],
        "pptx": ["application/vnd.openxmlformats-officedocument.presentationml.presentation"],
        "png": ["image/png"],
        "jpg": ["image/jpeg"],
        "jpeg": ["image/jpeg"],
        "gif": ["image/gif"],
        "txt": ["text/plain"],
    }
