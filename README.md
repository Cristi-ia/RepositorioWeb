# Repositorio Académico Inteligente

Plataforma web para que estudiantes almacenen, organicen y consulten
recursos académicos (PDF, Word, Excel, imágenes, presentaciones)
clasificados por materias y etiquetas.

Proyecto universitario — Ingeniería Telemática.

## Tecnologías

- Backend: Python 3 + Flask
- Base de datos: MySQL 8 (mysql-connector-python)
- Frontend: HTML5, CSS3, JavaScript, Bootstrap 5

## Estructura del proyecto

```
app.py                  Aplicación principal (todas las rutas)
config.py                Configuración (lee variables de entorno)
crear_admin.py            Script para crear el usuario administrador
requirements.txt
/database
  schema.sql              Definición de tablas (3FN)
  seed.sql                 Roles iniciales
  conexion.py               Conexión y ejecución de consultas a MySQL
/utils
  validaciones.py            Validación de formularios y archivos
  seguridad.py                 Hashing de contraseñas y control de acceso
  manejo_archivos.py            Guardado seguro de archivos subidos
/templates                       Vistas Jinja2 (Bootstrap 5)
/static                            CSS y JavaScript
/uploads                             Archivos subidos (organizados por materia)
/backup
  backup_bd.py                        Respaldo automático de la base de datos
  estadisticas.py                       Generación de estadísticas
```

## Instalación

1. Crear un entorno virtual e instalar dependencias:

   ```bash
   python -m venv venv
   source venv/bin/activate        # En Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Crear la base de datos ejecutando los scripts SQL en MySQL:

   ```bash
   mysql -u root -p < database/schema.sql
   mysql -u root -p < database/seed.sql
   ```

   > Si ya tenías la base de datos creada de una versión anterior del
   > proyecto (antes del módulo de usuarios y solicitudes de docente),
   > NO vuelvas a correr `schema.sql`. Ejecuta solo la migración:
   > ```bash
   > mysql -u root -p < database/migracion_v2.sql
   > ```

3. Configurar las variables de entorno:

   ```bash
   cp .env.example .env
   # Editar .env con tus credenciales reales de MySQL
   ```

4. Crear el usuario administrador inicial:

   ```bash
   python crear_admin.py
   ```

5. Ejecutar la aplicación:

   ```bash
   python app.py
   ```

   La aplicación quedará disponible en `http://localhost:5000`.

## Módulo de respaldo y estadísticas

Estos scripts son independientes de la aplicación web y pueden
ejecutarse manualmente o programarse (cron / Programador de tareas):

```bash
python backup/backup_bd.py       # Genera un respaldo .sql en /backup/AAAA-MM-DD/
python backup/estadisticas.py    # Genera un reporte de estadísticas en /backup/AAAA-MM-DD/
```

Requiere tener `mysqldump` instalado y accesible desde la línea de comandos.

## Roles del sistema

- **administrador**: control total (elimina materias, etiquetas y cualquier documento; gestiona usuarios y solicitudes de docente). No puede desactivar, eliminar ni cambiar su propio rol mientras está autenticado.
- **docente**: puede crear y editar materias, subir documentos.
- **estudiante**: puede consultar, subir y descargar documentos (rol por defecto al registrarse). Puede solicitar el rol de docente desde el navbar.

## Módulo de administración de usuarios (solo administrador)

- `/usuarios`: listado con nombre, correo, rol, estado, fecha de registro y último acceso.
- Crear, editar (incluye cambio de rol y activar/desactivar) y eliminar usuarios.
- Al eliminar un usuario con documentos, materias o descargas asociadas, el sistema lo desactiva en vez de borrarlo, para no romper la integridad referencial.

## Solicitudes de docente

- Un estudiante puede pedir el rol de docente desde el botón en el navbar.
- El administrador revisa las solicitudes en `/solicitudes-docente` y puede aprobarlas (el usuario pasa a docente automáticamente) o rechazarlas.
- No se permiten solicitudes duplicadas mientras haya una pendiente.

## Creación rápida de materias y etiquetas

Desde el formulario "Subir documento", los botones "+ Nueva materia" y "+ Nueva etiqueta" abren un modal de Bootstrap y las crean sin salir del formulario ni recargar la página (usan las mismas rutas `/materias/nueva` y `/etiquetas/nueva` mediante una petición AJAX).
