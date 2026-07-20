"""
Repositorio Académico Inteligente
----------------------------------
Aplicación principal Flask. Se mantiene en un solo archivo de rutas
(sin Blueprints) para facilitar su explicación en una sustentación
universitaria. Las responsabilidades de validación, seguridad y
manejo de archivos están separadas en /utils, y el acceso a datos
en /database, para no mezclar todo en una sola función gigante.
"""

import os
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, send_from_directory, abort, jsonify
)

from config import Config
from database.conexion import ejecutar_consulta
from utils.seguridad import crear_hash_password, verificar_password, login_requerido, rol_requerido
from utils.validaciones import (
    validar_email, validar_password, validar_texto_no_vacio,
    extension_permitida, mime_coincide_con_extension,
    validar_tamano_archivo, obtener_extension,
)
from utils.manejo_archivos import guardar_archivo, eliminar_archivo_fisico, formatear_tamano

app = Flask(__name__)
app.config.from_object(Config)
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

# Hace disponible la función de formato de tamaño dentro de las plantillas Jinja2
app.jinja_env.filters["formatear_tamano"] = formatear_tamano


# ============================================================
# RUTA RAÍZ
# ============================================================

@app.route("/")
def index():
    if "id_usuario" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# ============================================================
# AUTENTICACIÓN: registro, login, logout
# ============================================================

@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirmar_password = request.form.get("confirmar_password", "")

        errores = []
        if not validar_texto_no_vacio(nombre, 100):
            errores.append("El nombre es obligatorio y debe tener máximo 100 caracteres.")
        if not validar_email(email):
            errores.append("El correo electrónico no tiene un formato válido.")
        if not validar_password(password):
            errores.append("La contraseña debe tener al menos 6 caracteres.")
        if password != confirmar_password:
            errores.append("Las contraseñas no coinciden.")

        if not errores:
            existente, error_bd = ejecutar_consulta(
                "SELECT id_usuario FROM usuarios WHERE email = %s", (email,), obtener_uno=True
            )
            if error_bd:
                errores.append("Ocurrió un error al validar el correo. Intenta de nuevo.")
            elif existente:
                errores.append("Ya existe una cuenta registrada con ese correo.")

        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template("registro.html", nombre=nombre, email=email)

        # El rol por defecto para nuevos registros es "estudiante"
        rol, error_bd = ejecutar_consulta(
            "SELECT id_rol FROM roles WHERE nombre_rol = %s", ("estudiante",), obtener_uno=True
        )
        if error_bd or not rol:
            flash("No se pudo completar el registro. Contacta al administrador.", "danger")
            return render_template("registro.html", nombre=nombre, email=email)

        password_hash = crear_hash_password(password)
        _, error_bd = ejecutar_consulta(
            """INSERT INTO usuarios (id_rol, nombre, email, password_hash)
               VALUES (%s, %s, %s, %s)""",
            (rol["id_rol"], nombre, email, password_hash),
            commit=True,
        )
        if error_bd:
            flash("Ocurrió un error al crear tu cuenta. Intenta de nuevo.", "danger")
            return render_template("registro.html", nombre=nombre, email=email)

        flash("Cuenta creada con éxito. Ya puedes iniciar sesión.", "success")
        return redirect(url_for("login"))

    return render_template("registro.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        usuario, error_bd = ejecutar_consulta(
            """SELECT u.id_usuario, u.nombre, u.email, u.password_hash, u.activo,
                      r.nombre_rol
               FROM usuarios u
               JOIN roles r ON u.id_rol = r.id_rol
               WHERE u.email = %s""",
            (email,), obtener_uno=True,
        )

        if error_bd:
            flash("Ocurrió un error al iniciar sesión. Intenta de nuevo.", "danger")
        elif not usuario or not verificar_password(password, usuario["password_hash"]):
            flash("Correo o contraseña incorrectos.", "danger")
        elif not usuario["activo"]:
            flash("Tu cuenta se encuentra inactiva. Contacta al administrador.", "warning")
        else:
            session["id_usuario"] = usuario["id_usuario"]
            session["nombre"] = usuario["nombre"]
            session["nombre_rol"] = usuario["nombre_rol"]

            ejecutar_consulta(
                "UPDATE usuarios SET ultimo_acceso = NOW() WHERE id_usuario = %s",
                (usuario["id_usuario"],), commit=True,
            )

            flash(f"Bienvenido, {usuario['nombre']}.", "success")
            return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("login"))


# ============================================================
# DASHBOARD
# ============================================================

@app.route("/dashboard")
@login_requerido
def dashboard():
    total_documentos, _ = ejecutar_consulta("SELECT COUNT(*) AS total FROM documentos", obtener_uno=True)
    total_materias, _ = ejecutar_consulta("SELECT COUNT(*) AS total FROM materias", obtener_uno=True)
    total_usuarios, _ = ejecutar_consulta("SELECT COUNT(*) AS total FROM usuarios", obtener_uno=True)

    documentos_por_materia, _ = ejecutar_consulta(
        """SELECT m.nombre AS materia, COUNT(d.id_documento) AS total
           FROM materias m
           LEFT JOIN documentos d ON d.id_materia = m.id_materia
           GROUP BY m.id_materia, m.nombre
           ORDER BY total DESC
           LIMIT 8""",
        obtener_todos=True,
    )

    mas_descargados, _ = ejecutar_consulta(
        """SELECT titulo, descargas_totales
           FROM documentos
           ORDER BY descargas_totales DESC
           LIMIT 5""",
        obtener_todos=True,
    )

    return render_template(
        "dashboard.html",
        total_documentos=(total_documentos or {}).get("total", 0),
        total_materias=(total_materias or {}).get("total", 0),
        total_usuarios=(total_usuarios or {}).get("total", 0),
        documentos_por_materia=documentos_por_materia or [],
        mas_descargados=mas_descargados or [],
    )


# ============================================================
# MATERIAS (CRUD)
# ============================================================

@app.route("/materias")
@login_requerido
def listar_materias():
    materias, _ = ejecutar_consulta(
        """SELECT m.id_materia, m.nombre, m.codigo, m.descripcion,
                  COUNT(d.id_documento) AS total_documentos
           FROM materias m
           LEFT JOIN documentos d ON d.id_materia = m.id_materia
           GROUP BY m.id_materia
           ORDER BY m.nombre""",
        obtener_todos=True,
    )
    return render_template("materias.html", materias=materias or [])


@app.route("/materias/nueva", methods=["GET", "POST"])
@login_requerido
@rol_requerido("administrador", "docente")
def nueva_materia():
    es_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        codigo = request.form.get("codigo", "").strip().upper()
        descripcion = request.form.get("descripcion", "").strip()

        errores = []
        if not validar_texto_no_vacio(nombre, 120):
            errores.append("El nombre de la materia es obligatorio.")
        if not validar_texto_no_vacio(codigo, 20):
            errores.append("El código de la materia es obligatorio.")

        if not errores:
            existente_codigo, _ = ejecutar_consulta(
                "SELECT id_materia FROM materias WHERE codigo = %s", (codigo,), obtener_uno=True
            )
            if existente_codigo:
                errores.append("Ya existe una materia registrada con ese código.")

            existente_nombre, _ = ejecutar_consulta(
                "SELECT id_materia FROM materias WHERE nombre = %s", (nombre,), obtener_uno=True
            )
            if existente_nombre:
                errores.append("Ya existe una materia registrada con ese nombre.")

        if errores:
            if es_ajax:
                return jsonify({"exito": False, "errores": errores}), 400
            for e in errores:
                flash(e, "danger")
            return render_template("materia_form.html", materia=request.form)

        id_materia, error_bd = ejecutar_consulta(
            """INSERT INTO materias (nombre, codigo, descripcion, id_usuario_creador)
               VALUES (%s, %s, %s, %s)""",
            (nombre, codigo, descripcion, session["id_usuario"]),
            commit=True,
        )
        if error_bd:
            if es_ajax:
                return jsonify({"exito": False, "errores": ["Ocurrió un error al crear la materia."]}), 500
            flash("Ocurrió un error al crear la materia.", "danger")
            return render_template("materia_form.html", materia=request.form)

        if es_ajax:
            return jsonify({"exito": True, "id_materia": id_materia, "nombre": nombre, "codigo": codigo})

        flash("Materia creada correctamente.", "success")
        return redirect(url_for("listar_materias"))

    return render_template("materia_form.html", materia=None)


@app.route("/materias/editar/<int:id_materia>", methods=["GET", "POST"])
@login_requerido
@rol_requerido("administrador", "docente")
def editar_materia(id_materia):
    materia, _ = ejecutar_consulta(
        "SELECT * FROM materias WHERE id_materia = %s", (id_materia,), obtener_uno=True
    )
    if not materia:
        abort(404)

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        codigo = request.form.get("codigo", "").strip().upper()
        descripcion = request.form.get("descripcion", "").strip()

        errores = []
        if not validar_texto_no_vacio(nombre, 120):
            errores.append("El nombre de la materia es obligatorio.")
        if not validar_texto_no_vacio(codigo, 20):
            errores.append("El código de la materia es obligatorio.")

        if not errores:
            duplicado_codigo, _ = ejecutar_consulta(
                "SELECT id_materia FROM materias WHERE codigo = %s AND id_materia != %s",
                (codigo, id_materia), obtener_uno=True,
            )
            if duplicado_codigo:
                errores.append("Ya existe otra materia con ese código.")

            duplicado_nombre, _ = ejecutar_consulta(
                "SELECT id_materia FROM materias WHERE nombre = %s AND id_materia != %s",
                (nombre, id_materia), obtener_uno=True,
            )
            if duplicado_nombre:
                errores.append("Ya existe otra materia con ese nombre.")

        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template("materia_form.html", materia=materia)

        _, error_bd = ejecutar_consulta(
            "UPDATE materias SET nombre=%s, codigo=%s, descripcion=%s WHERE id_materia=%s",
            (nombre, codigo, descripcion, id_materia), commit=True,
        )
        if error_bd:
            flash("Ocurrió un error al actualizar la materia.", "danger")
        else:
            flash("Materia actualizada correctamente.", "success")
        return redirect(url_for("listar_materias"))

    return render_template("materia_form.html", materia=materia)


@app.route("/materias/eliminar/<int:id_materia>", methods=["POST"])
@login_requerido
@rol_requerido("administrador")
def eliminar_materia(id_materia):
    con_documentos, _ = ejecutar_consulta(
        "SELECT COUNT(*) AS total FROM documentos WHERE id_materia = %s", (id_materia,), obtener_uno=True
    )
    if con_documentos and con_documentos["total"] > 0:
        flash("No se puede eliminar la materia: tiene documentos asociados.", "warning")
        return redirect(url_for("listar_materias"))

    _, error_bd = ejecutar_consulta(
        "DELETE FROM materias WHERE id_materia = %s", (id_materia,), commit=True
    )
    if error_bd:
        flash("Ocurrió un error al eliminar la materia.", "danger")
    else:
        flash("Materia eliminada correctamente.", "success")
    return redirect(url_for("listar_materias"))


# ============================================================
# ETIQUETAS (CRUD)
# ============================================================

@app.route("/etiquetas")
@login_requerido
def listar_etiquetas():
    etiquetas, _ = ejecutar_consulta(
        """SELECT e.id_etiqueta, e.nombre, COUNT(de.id_documento) AS total_usos
           FROM etiquetas e
           LEFT JOIN documento_etiqueta de ON de.id_etiqueta = e.id_etiqueta
           GROUP BY e.id_etiqueta
           ORDER BY e.nombre""",
        obtener_todos=True,
    )
    return render_template("etiquetas.html", etiquetas=etiquetas or [])


@app.route("/etiquetas/nueva", methods=["POST"])
@login_requerido
def nueva_etiqueta():
    es_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"
    nombre = request.form.get("nombre", "").strip().lower()

    if not validar_texto_no_vacio(nombre, 50):
        mensaje = "El nombre de la etiqueta es obligatorio."
        if es_ajax:
            return jsonify({"exito": False, "errores": [mensaje]}), 400
        flash(mensaje, "danger")
        return redirect(url_for("listar_etiquetas"))

    existente, _ = ejecutar_consulta(
        "SELECT id_etiqueta FROM etiquetas WHERE nombre = %s", (nombre,), obtener_uno=True
    )
    if existente:
        if es_ajax:
            # Ya existe: se devuelve igualmente su id para que el formulario
            # de subida la deje seleccionada, sin bloquear al usuario.
            return jsonify({
                "exito": True, "ya_existia": True,
                "id_etiqueta": existente["id_etiqueta"], "nombre": nombre,
            })
        flash("Esa etiqueta ya existe.", "warning")
        return redirect(url_for("listar_etiquetas"))

    id_etiqueta, error_bd = ejecutar_consulta(
        "INSERT INTO etiquetas (nombre) VALUES (%s)", (nombre,), commit=True
    )
    if error_bd:
        if es_ajax:
            return jsonify({"exito": False, "errores": ["Ocurrió un error al crear la etiqueta."]}), 500
        flash("Ocurrió un error al crear la etiqueta.", "danger")
        return redirect(url_for("listar_etiquetas"))

    if es_ajax:
        return jsonify({"exito": True, "ya_existia": False, "id_etiqueta": id_etiqueta, "nombre": nombre})

    flash("Etiqueta creada correctamente.", "success")
    return redirect(url_for("listar_etiquetas"))


@app.route("/etiquetas/eliminar/<int:id_etiqueta>", methods=["POST"])
@login_requerido
@rol_requerido("administrador")
def eliminar_etiqueta(id_etiqueta):
    _, error_bd = ejecutar_consulta(
        "DELETE FROM etiquetas WHERE id_etiqueta = %s", (id_etiqueta,), commit=True
    )
    if error_bd:
        flash("Ocurrió un error al eliminar la etiqueta.", "danger")
    else:
        flash("Etiqueta eliminada correctamente.", "success")
    return redirect(url_for("listar_etiquetas"))


# ============================================================
# DOCUMENTOS: listar, buscar, subir, descargar, eliminar
# ============================================================

@app.route("/documentos")
@login_requerido
def listar_documentos():
    termino_busqueda = request.args.get("q", "").strip()
    id_materia_filtro = request.args.get("materia", type=int)
    id_etiqueta_filtro = request.args.get("etiqueta", type=int)

    condiciones = ["1=1"]
    parametros = []

    if termino_busqueda:
        condiciones.append("(d.titulo LIKE %s OR d.descripcion LIKE %s)")
        comodin = f"%{termino_busqueda}%"
        parametros.extend([comodin, comodin])

    if id_materia_filtro:
        condiciones.append("d.id_materia = %s")
        parametros.append(id_materia_filtro)

    if id_etiqueta_filtro:
        condiciones.append(
            "d.id_documento IN (SELECT id_documento FROM documento_etiqueta WHERE id_etiqueta = %s)"
        )
        parametros.append(id_etiqueta_filtro)

    query = f"""
        SELECT d.id_documento, d.titulo, d.descripcion, d.extension,
               d.tamano_bytes, d.fecha_subida, d.descargas_totales,
               m.nombre AS nombre_materia, u.nombre AS nombre_usuario
        FROM documentos d
        JOIN materias m ON m.id_materia = d.id_materia
        JOIN usuarios u ON u.id_usuario = d.id_usuario
        WHERE {' AND '.join(condiciones)}
        ORDER BY d.fecha_subida DESC
    """
    documentos, _ = ejecutar_consulta(query, tuple(parametros), obtener_todos=True)

    # Etiquetas de cada documento (consulta simple, adecuada para el volumen esperado)
    for doc in (documentos or []):
        etiquetas_doc, _ = ejecutar_consulta(
            """SELECT e.nombre FROM etiquetas e
               JOIN documento_etiqueta de ON de.id_etiqueta = e.id_etiqueta
               WHERE de.id_documento = %s""",
            (doc["id_documento"],), obtener_todos=True,
        )
        doc["etiquetas"] = [e["nombre"] for e in (etiquetas_doc or [])]

    materias, _ = ejecutar_consulta("SELECT id_materia, nombre FROM materias ORDER BY nombre", obtener_todos=True)
    etiquetas, _ = ejecutar_consulta("SELECT id_etiqueta, nombre FROM etiquetas ORDER BY nombre", obtener_todos=True)

    return render_template(
        "documentos.html",
        documentos=documentos or [],
        materias=materias or [],
        etiquetas=etiquetas or [],
        termino_busqueda=termino_busqueda,
        id_materia_filtro=id_materia_filtro,
        id_etiqueta_filtro=id_etiqueta_filtro,
    )


@app.route("/documentos/subir", methods=["GET", "POST"])
@login_requerido
def subir_documento():
    materias, _ = ejecutar_consulta("SELECT id_materia, nombre FROM materias ORDER BY nombre", obtener_todos=True)
    etiquetas, _ = ejecutar_consulta("SELECT id_etiqueta, nombre FROM etiquetas ORDER BY nombre", obtener_todos=True)

    if request.method == "POST":
        titulo = request.form.get("titulo", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        id_materia = request.form.get("id_materia", type=int)
        etiquetas_seleccionadas = request.form.getlist("etiquetas")
        archivo = request.files.get("archivo")

        errores = []
        if not validar_texto_no_vacio(titulo, 150):
            errores.append("El título del documento es obligatorio.")
        if not id_materia:
            errores.append("Debes seleccionar una materia.")
        if not archivo or archivo.filename == "":
            errores.append("Debes seleccionar un archivo para subir.")
        elif not extension_permitida(archivo.filename):
            errores.append("El tipo de archivo no está permitido.")
        else:
            extension = obtener_extension(archivo.filename)
            tamano_ok, _ = validar_tamano_archivo(archivo, Config.MAX_CONTENT_LENGTH)
            if not tamano_ok:
                errores.append("El archivo supera el tamaño máximo permitido (20 MB).")
            elif not mime_coincide_con_extension(archivo, extension):
                errores.append("El contenido del archivo no coincide con su extensión.")

        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template("documento_form.html", materias=materias or [], etiquetas=etiquetas or [])

        datos_archivo = guardar_archivo(archivo, id_materia)

        id_documento, error_bd = ejecutar_consulta(
            """INSERT INTO documentos
               (id_materia, id_usuario, titulo, descripcion, nombre_archivo_original,
                nombre_archivo_sistema, extension, tamano_bytes, ruta_almacenamiento)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (
                id_materia, session["id_usuario"], titulo, descripcion,
                datos_archivo["nombre_archivo_original"], datos_archivo["nombre_archivo_sistema"],
                datos_archivo["extension"], datos_archivo["tamano_bytes"], datos_archivo["ruta_almacenamiento"],
            ),
            commit=True,
        )

        if error_bd:
            eliminar_archivo_fisico(datos_archivo["ruta_almacenamiento"])
            flash("Ocurrió un error al guardar el documento en la base de datos.", "danger")
            return render_template("documento_form.html", materias=materias or [], etiquetas=etiquetas or [])

        for id_etiqueta in etiquetas_seleccionadas:
            ejecutar_consulta(
                "INSERT INTO documento_etiqueta (id_documento, id_etiqueta) VALUES (%s, %s)",
                (id_documento, id_etiqueta), commit=True,
            )

        flash("Documento subido correctamente.", "success")
        return redirect(url_for("listar_documentos"))

    return render_template("documento_form.html", materias=materias or [], etiquetas=etiquetas or [])


@app.route("/documentos/descargar/<int:id_documento>")
@login_requerido
def descargar_documento(id_documento):
    documento, _ = ejecutar_consulta(
        "SELECT * FROM documentos WHERE id_documento = %s", (id_documento,), obtener_uno=True
    )
    if not documento:
        abort(404)

    ejecutar_consulta(
        "UPDATE documentos SET descargas_totales = descargas_totales + 1 WHERE id_documento = %s",
        (id_documento,), commit=True,
    )
    ejecutar_consulta(
        """INSERT INTO historial_descargas (id_documento, id_usuario, ip_origen)
           VALUES (%s, %s, %s)""",
        (id_documento, session["id_usuario"], request.remote_addr), commit=True,
    )

    carpeta = os.path.dirname(os.path.join(Config.UPLOAD_FOLDER, documento["ruta_almacenamiento"]))
    return send_from_directory(
        carpeta,
        documento["nombre_archivo_sistema"],
        as_attachment=True,
        download_name=documento["nombre_archivo_original"],
    )


@app.route("/documentos/eliminar/<int:id_documento>", methods=["POST"])
@login_requerido
def eliminar_documento(id_documento):
    documento, _ = ejecutar_consulta(
        "SELECT * FROM documentos WHERE id_documento = %s", (id_documento,), obtener_uno=True
    )
    if not documento:
        abort(404)

    # Solo el dueño del documento o un administrador pueden eliminarlo
    es_propietario = documento["id_usuario"] == session["id_usuario"]
    es_administrador = session.get("nombre_rol") == "administrador"
    if not (es_propietario or es_administrador):
        flash("No tienes permiso para eliminar este documento.", "danger")
        return redirect(url_for("listar_documentos"))

    _, error_bd = ejecutar_consulta(
        "DELETE FROM documentos WHERE id_documento = %s", (id_documento,), commit=True
    )
    if error_bd:
        flash("Ocurrió un error al eliminar el documento.", "danger")
    else:
        eliminar_archivo_fisico(documento["ruta_almacenamiento"])
        flash("Documento eliminado correctamente.", "success")

    return redirect(url_for("listar_documentos"))


# ============================================================
# ADMINISTRACIÓN DE USUARIOS (solo administrador)
# ============================================================

@app.route("/usuarios")
@login_requerido
@rol_requerido("administrador")
def listar_usuarios():
    usuarios, _ = ejecutar_consulta(
        """SELECT u.id_usuario, u.nombre, u.email, u.activo, u.fecha_registro,
                  u.ultimo_acceso, r.nombre_rol
           FROM usuarios u
           JOIN roles r ON r.id_rol = u.id_rol
           ORDER BY u.nombre""",
        obtener_todos=True,
    )
    return render_template("usuarios.html", usuarios=usuarios or [])


@app.route("/usuarios/nuevo", methods=["GET", "POST"])
@login_requerido
@rol_requerido("administrador")
def nuevo_usuario():
    roles, _ = ejecutar_consulta("SELECT id_rol, nombre_rol FROM roles ORDER BY nombre_rol", obtener_todos=True)

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        id_rol = request.form.get("id_rol", type=int)

        errores = []
        if not validar_texto_no_vacio(nombre, 100):
            errores.append("El nombre es obligatorio.")
        if not validar_email(email):
            errores.append("El correo electrónico no tiene un formato válido.")
        if not validar_password(password):
            errores.append("La contraseña debe tener al menos 6 caracteres.")
        if not id_rol:
            errores.append("Debes seleccionar un rol.")

        if not errores:
            existente, _ = ejecutar_consulta(
                "SELECT id_usuario FROM usuarios WHERE email = %s", (email,), obtener_uno=True
            )
            if existente:
                errores.append("Ya existe una cuenta registrada con ese correo.")

        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template("usuario_form.html", usuario=request.form, roles=roles or [])

        password_hash = crear_hash_password(password)
        _, error_bd = ejecutar_consulta(
            """INSERT INTO usuarios (id_rol, nombre, email, password_hash)
               VALUES (%s, %s, %s, %s)""",
            (id_rol, nombre, email, password_hash), commit=True,
        )
        if error_bd:
            flash("Ocurrió un error al crear el usuario.", "danger")
            return render_template("usuario_form.html", usuario=request.form, roles=roles or [])

        flash("Usuario creado correctamente.", "success")
        return redirect(url_for("listar_usuarios"))

    return render_template("usuario_form.html", usuario=None, roles=roles or [])


@app.route("/usuarios/editar/<int:id_usuario>", methods=["GET", "POST"])
@login_requerido
@rol_requerido("administrador")
def editar_usuario(id_usuario):
    usuario, _ = ejecutar_consulta(
        "SELECT * FROM usuarios WHERE id_usuario = %s", (id_usuario,), obtener_uno=True
    )
    if not usuario:
        abort(404)
    roles, _ = ejecutar_consulta("SELECT id_rol, nombre_rol FROM roles ORDER BY nombre_rol", obtener_todos=True)

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        email = request.form.get("email", "").strip().lower()
        id_rol = request.form.get("id_rol", type=int)
        activo = 1 if request.form.get("activo") == "on" else 0
        nueva_password = request.form.get("password", "")

        # Un administrador no puede desactivarse ni degradarse a sí mismo
        # mientras está autenticado, para no dejar el sistema sin admin activo.
        if id_usuario == session["id_usuario"] and (not activo or id_rol != usuario["id_rol"]):
            flash("No puedes cambiar tu propio estado o rol mientras estás autenticado.", "warning")
            return redirect(url_for("listar_usuarios"))

        errores = []
        if not validar_texto_no_vacio(nombre, 100):
            errores.append("El nombre es obligatorio.")
        if not validar_email(email):
            errores.append("El correo electrónico no tiene un formato válido.")
        if not id_rol:
            errores.append("Debes seleccionar un rol.")
        if nueva_password and not validar_password(nueva_password):
            errores.append("Si vas a cambiar la contraseña, debe tener al menos 6 caracteres.")

        if not errores:
            duplicado, _ = ejecutar_consulta(
                "SELECT id_usuario FROM usuarios WHERE email = %s AND id_usuario != %s",
                (email, id_usuario), obtener_uno=True,
            )
            if duplicado:
                errores.append("Ya existe otro usuario con ese correo.")

        if errores:
            for e in errores:
                flash(e, "danger")
            return render_template("usuario_form.html", usuario=usuario, roles=roles or [])

        if nueva_password:
            password_hash = crear_hash_password(nueva_password)
            _, error_bd = ejecutar_consulta(
                """UPDATE usuarios SET nombre=%s, email=%s, id_rol=%s, activo=%s, password_hash=%s
                   WHERE id_usuario=%s""",
                (nombre, email, id_rol, activo, password_hash, id_usuario), commit=True,
            )
        else:
            _, error_bd = ejecutar_consulta(
                "UPDATE usuarios SET nombre=%s, email=%s, id_rol=%s, activo=%s WHERE id_usuario=%s",
                (nombre, email, id_rol, activo, id_usuario), commit=True,
            )

        if error_bd:
            flash("Ocurrió un error al actualizar el usuario.", "danger")
        else:
            flash("Usuario actualizado correctamente.", "success")
        return redirect(url_for("listar_usuarios"))

    return render_template("usuario_form.html", usuario=usuario, roles=roles or [])


@app.route("/usuarios/eliminar/<int:id_usuario>", methods=["POST"])
@login_requerido
@rol_requerido("administrador")
def eliminar_usuario(id_usuario):
    if id_usuario == session["id_usuario"]:
        flash("No puedes eliminar ni desactivar tu propia cuenta mientras estás autenticado.", "warning")
        return redirect(url_for("listar_usuarios"))

    usuario, _ = ejecutar_consulta(
        "SELECT * FROM usuarios WHERE id_usuario = %s", (id_usuario,), obtener_uno=True
    )
    if not usuario:
        abort(404)

    # Verifica relaciones en las tablas donde el usuario participa como autor/actor.
    # Si tiene alguna, se conserva la integridad referencial desactivando la cuenta
    # en vez de eliminarla físicamente (mismo criterio que ya usa eliminar_materia()).
    tiene_documentos, _ = ejecutar_consulta(
        "SELECT COUNT(*) AS total FROM documentos WHERE id_usuario = %s", (id_usuario,), obtener_uno=True
    )
    tiene_materias, _ = ejecutar_consulta(
        "SELECT COUNT(*) AS total FROM materias WHERE id_usuario_creador = %s", (id_usuario,), obtener_uno=True
    )
    tiene_descargas, _ = ejecutar_consulta(
        "SELECT COUNT(*) AS total FROM historial_descargas WHERE id_usuario = %s", (id_usuario,), obtener_uno=True
    )

    tiene_relaciones = (
        (tiene_documentos and tiene_documentos["total"] > 0)
        or (tiene_materias and tiene_materias["total"] > 0)
        or (tiene_descargas and tiene_descargas["total"] > 0)
    )

    if tiene_relaciones:
        _, error_bd = ejecutar_consulta(
            "UPDATE usuarios SET activo = 0 WHERE id_usuario = %s", (id_usuario,), commit=True
        )
        mensaje_exito = "El usuario tiene documentos o registros asociados: se desactivó la cuenta para conservar el historial."
    else:
        _, error_bd = ejecutar_consulta(
            "DELETE FROM usuarios WHERE id_usuario = %s", (id_usuario,), commit=True
        )
        mensaje_exito = "Usuario eliminado correctamente."

    if error_bd:
        flash("Ocurrió un error al procesar la solicitud.", "danger")
    else:
        flash(mensaje_exito, "success")

    return redirect(url_for("listar_usuarios"))


# ============================================================
# SOLICITUDES DE DOCENTE
# ============================================================

@app.route("/solicitudes-docente/nueva", methods=["POST"])
@login_requerido
def solicitar_docente():
    if session.get("nombre_rol") in ("docente", "administrador"):
        flash("Ya tienes un rol con permisos de docente.", "info")
        return redirect(url_for("dashboard"))

    pendiente, _ = ejecutar_consulta(
        """SELECT id_solicitud FROM solicitudes_docente
           WHERE id_usuario = %s AND estado = 'pendiente'""",
        (session["id_usuario"],), obtener_uno=True,
    )
    if pendiente:
        flash("Ya tienes una solicitud de docente pendiente de revisión.", "info")
        return redirect(url_for("dashboard"))

    _, error_bd = ejecutar_consulta(
        "INSERT INTO solicitudes_docente (id_usuario) VALUES (%s)",
        (session["id_usuario"],), commit=True,
    )
    if error_bd:
        flash("Ocurrió un error al enviar tu solicitud. Intenta de nuevo.", "danger")
    else:
        flash("Tu solicitud fue enviada. Un administrador la revisará pronto.", "success")

    return redirect(url_for("dashboard"))


@app.route("/solicitudes-docente")
@login_requerido
@rol_requerido("administrador")
def listar_solicitudes_docente():
    solicitudes, _ = ejecutar_consulta(
        """SELECT s.id_solicitud, s.fecha_solicitud, s.estado, s.fecha_resolucion,
                  u.nombre, u.email
           FROM solicitudes_docente s
           JOIN usuarios u ON u.id_usuario = s.id_usuario
           ORDER BY (s.estado = 'pendiente') DESC, s.fecha_solicitud DESC""",
        obtener_todos=True,
    )
    return render_template("solicitudes_docente.html", solicitudes=solicitudes or [])


@app.route("/solicitudes-docente/<int:id_solicitud>/aprobar", methods=["POST"])
@login_requerido
@rol_requerido("administrador")
def aprobar_solicitud_docente(id_solicitud):
    solicitud, _ = ejecutar_consulta(
        "SELECT * FROM solicitudes_docente WHERE id_solicitud = %s", (id_solicitud,), obtener_uno=True
    )
    if not solicitud:
        abort(404)
    if solicitud["estado"] != "pendiente":
        flash("Esta solicitud ya fue resuelta anteriormente.", "warning")
        return redirect(url_for("listar_solicitudes_docente"))

    rol_docente, _ = ejecutar_consulta(
        "SELECT id_rol FROM roles WHERE nombre_rol = %s", ("docente",), obtener_uno=True
    )
    if not rol_docente:
        flash("No se encontró el rol 'docente' en el sistema.", "danger")
        return redirect(url_for("listar_solicitudes_docente"))

    ejecutar_consulta(
        "UPDATE usuarios SET id_rol = %s WHERE id_usuario = %s",
        (rol_docente["id_rol"], solicitud["id_usuario"]), commit=True,
    )
    ejecutar_consulta(
        """UPDATE solicitudes_docente SET estado = 'aprobada', fecha_resolucion = NOW()
           WHERE id_solicitud = %s""",
        (id_solicitud,), commit=True,
    )

    flash("Solicitud aprobada. El usuario ahora tiene rol de docente.", "success")
    return redirect(url_for("listar_solicitudes_docente"))


@app.route("/solicitudes-docente/<int:id_solicitud>/rechazar", methods=["POST"])
@login_requerido
@rol_requerido("administrador")
def rechazar_solicitud_docente(id_solicitud):
    solicitud, _ = ejecutar_consulta(
        "SELECT * FROM solicitudes_docente WHERE id_solicitud = %s", (id_solicitud,), obtener_uno=True
    )
    if not solicitud:
        abort(404)
    if solicitud["estado"] != "pendiente":
        flash("Esta solicitud ya fue resuelta anteriormente.", "warning")
        return redirect(url_for("listar_solicitudes_docente"))

    ejecutar_consulta(
        """UPDATE solicitudes_docente SET estado = 'rechazada', fecha_resolucion = NOW()
           WHERE id_solicitud = %s""",
        (id_solicitud,), commit=True,
    )

    flash("Solicitud rechazada.", "info")
    return redirect(url_for("listar_solicitudes_docente"))


# ============================================================
# MANEJO CENTRALIZADO DE ERRORES
# ============================================================

@app.errorhandler(404)
def error_404(e):
    return render_template("error.html", codigo=404, mensaje="La página que buscas no existe."), 404


@app.errorhandler(413)
def error_413(e):
    return render_template("error.html", codigo=413, mensaje="El archivo supera el tamaño máximo permitido."), 413


@app.errorhandler(500)
def error_500(e):
    return render_template("error.html", codigo=500, mensaje="Ocurrió un error interno. Intenta de nuevo."), 500


if __name__ == "__main__":
    app.run(debug=True)
