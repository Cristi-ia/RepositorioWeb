-- ============================================================
-- Datos iniciales - Repositorio Académico Inteligente
-- ============================================================

USE repositorio_academico;

-- Roles base del sistema
INSERT INTO roles (nombre_rol, descripcion) VALUES
    ('administrador', 'Control total del sistema'),
    ('docente', 'Puede crear materias y subir documentos'),
    ('estudiante', 'Puede consultar y descargar documentos');

-- Nota: el usuario administrador inicial se crea mejor desde
-- la aplicación (script crear_admin.py) para que la contraseña
-- quede hasheada correctamente con Werkzeug. Ver README.md.
