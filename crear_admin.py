"""
Script auxiliar para crear el usuario administrador inicial.
Se ejecuta una sola vez, después de cargar schema.sql y seed.sql.

Uso:
    python crear_admin.py
"""

from database.conexion import ejecutar_consulta
from utils.seguridad import crear_hash_password
from utils.validaciones import validar_email, validar_password


def crear_admin():
    print("=== Creación del usuario administrador ===")
    nombre = input("Nombre completo: ").strip()
    email = input("Correo electrónico: ").strip().lower()
    password = input("Contraseña (mínimo 6 caracteres): ")

    if not nombre:
        print("El nombre no puede estar vacío.")
        return
    if not validar_email(email):
        print("El correo no tiene un formato válido.")
        return
    if not validar_password(password):
        print("La contraseña debe tener al menos 6 caracteres.")
        return

    rol, error = ejecutar_consulta(
        "SELECT id_rol FROM roles WHERE nombre_rol = %s", ("administrador",), obtener_uno=True
    )
    if error or not rol:
        print("No se encontró el rol 'administrador'. Ejecuta primero seed.sql.")
        return

    existente, _ = ejecutar_consulta(
        "SELECT id_usuario FROM usuarios WHERE email = %s", (email,), obtener_uno=True
    )
    if existente:
        print("Ya existe un usuario con ese correo.")
        return

    password_hash = crear_hash_password(password)
    _, error = ejecutar_consulta(
        """INSERT INTO usuarios (id_rol, nombre, email, password_hash)
           VALUES (%s, %s, %s, %s)""",
        (rol["id_rol"], nombre, email, password_hash),
        commit=True,
    )

    if error:
        print(f"Ocurrió un error al crear el administrador: {error}")
    else:
        print(f"Administrador '{nombre}' creado correctamente.")


if __name__ == "__main__":
    crear_admin()
