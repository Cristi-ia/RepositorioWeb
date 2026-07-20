"""
Utilidades de seguridad: hashing de contraseñas y control de acceso.
"""

from functools import wraps
from flask import session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash


def crear_hash_password(password_plano):
    """Genera un hash seguro de la contraseña (nunca se guarda en texto plano)."""
    return generate_password_hash(password_plano)


def verificar_password(password_plano, password_hash):
    """Compara una contraseña ingresada contra su hash almacenado."""
    return check_password_hash(password_hash, password_plano)


def login_requerido(vista):
    """Decorador: exige que el usuario haya iniciado sesión."""
    @wraps(vista)
    def envoltura(*args, **kwargs):
        if "id_usuario" not in session:
            flash("Debes iniciar sesión para acceder a esta página.", "warning")
            return redirect(url_for("login"))
        return vista(*args, **kwargs)
    return envoltura


def rol_requerido(*roles_permitidos):
    """Decorador: exige que el usuario tenga uno de los roles indicados."""
    def decorador(vista):
        @wraps(vista)
        def envoltura(*args, **kwargs):
            if "id_usuario" not in session:
                flash("Debes iniciar sesión para acceder a esta página.", "warning")
                return redirect(url_for("login"))
            if session.get("nombre_rol") not in roles_permitidos:
                flash("No tienes permisos para acceder a esta sección.", "danger")
                return redirect(url_for("dashboard"))
            return vista(*args, **kwargs)
        return envoltura
    return decorador
