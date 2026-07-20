/* ============================================================
   Repositorio Académico Inteligente — JavaScript principal
   Vanilla JS, sin dependencias externas.
   ============================================================ */

document.addEventListener("DOMContentLoaded", function () {
  inicializarCierreAutomaticoDeAlertas();
  inicializarZonaDeArrastreDeArchivos();
  inicializarValidacionConfirmarPassword();
  inicializarContadorDeCaracteres();
});

/**
 * Cierra automáticamente las alertas (mensajes flash) después de
 * unos segundos, para que no queden ocupando espacio en pantalla.
 */
function inicializarCierreAutomaticoDeAlertas() {
  const alertas = document.querySelectorAll(".alert");
  alertas.forEach(function (alerta) {
    setTimeout(function () {
      const instancia = bootstrap.Alert.getOrCreateInstance(alerta);
      instancia.close();
    }, 5000);
  });
}

/**
 * Habilita arrastrar y soltar un archivo sobre la zona de subida
 * en el formulario de documentos, y muestra el nombre del archivo
 * seleccionado para dar retroalimentación clara al usuario.
 */
function inicializarZonaDeArrastreDeArchivos() {
  const zona = document.getElementById("zonaArrastre");
  const input = document.getElementById("inputArchivo");
  const nombreArchivo = document.getElementById("nombreArchivoSeleccionado");

  if (!zona || !input) return;

  zona.addEventListener("click", function () {
    input.click();
  });

  ["dragenter", "dragover"].forEach(function (evento) {
    zona.addEventListener(evento, function (e) {
      e.preventDefault();
      e.stopPropagation();
      zona.classList.add("arrastre-activo");
    });
  });

  ["dragleave", "drop"].forEach(function (evento) {
    zona.addEventListener(evento, function (e) {
      e.preventDefault();
      e.stopPropagation();
      zona.classList.remove("arrastre-activo");
    });
  });

  zona.addEventListener("drop", function (e) {
    const archivos = e.dataTransfer.files;
    if (archivos.length > 0) {
      input.files = archivos;
      actualizarNombreArchivo();
    }
  });

  input.addEventListener("change", actualizarNombreArchivo);

  function actualizarNombreArchivo() {
    if (input.files.length > 0 && nombreArchivo) {
      const archivo = input.files[0];
      const tamanoMB = (archivo.size / (1024 * 1024)).toFixed(2);
      nombreArchivo.textContent = `${archivo.name} (${tamanoMB} MB)`;
      nombreArchivo.classList.remove("d-none");
    }
  }
}

/**
 * Valida en el cliente que la contraseña y su confirmación
 * coincidan antes de enviar el formulario de registro.
 * (La validación real y definitiva siempre ocurre en el servidor).
 */
function inicializarValidacionConfirmarPassword() {
  const password = document.querySelector('input[name="password"]');
  const confirmar = document.querySelector('input[name="confirmar_password"]');
  const formulario = document.querySelector("form");

  if (!password || !confirmar || !formulario) return;

  formulario.addEventListener("submit", function (e) {
    if (password.value !== confirmar.value) {
      e.preventDefault();
      confirmar.classList.add("is-invalid");

      let mensaje = confirmar.parentElement.querySelector(".invalid-feedback");
      if (!mensaje) {
        mensaje = document.createElement("div");
        mensaje.className = "invalid-feedback";
        mensaje.textContent = "Las contraseñas no coinciden.";
        confirmar.parentElement.appendChild(mensaje);
      }
    }
  });

  confirmar.addEventListener("input", function () {
    confirmar.classList.remove("is-invalid");
  });
}

/**
 * Habilita la creación rápida de materias y etiquetas desde los
 * modales del formulario "Subir documento", sin recargar la
 * página. Reutiliza las mismas rutas Flask (/materias/nueva y
 * /etiquetas/nueva) que ya existen, distinguiendo la petición
 * como AJAX mediante la cabecera X-Requested-With.
 */
function inicializarCreacionRapidaMateriaYEtiqueta(opciones) {
  const btnGuardarMateria = document.getElementById("btnGuardarMateria");
  const btnGuardarEtiqueta = document.getElementById("btnGuardarEtiqueta");

  if (btnGuardarMateria) {
    btnGuardarMateria.addEventListener("click", function () {
      const nombre = document.getElementById("inputNombreMateria").value.trim();
      const codigo = document.getElementById("inputCodigoMateria").value.trim();
      const descripcion = document.getElementById("inputDescripcionMateria").value.trim();
      const cajaErrores = document.getElementById("erroresNuevaMateria");

      const datos = new URLSearchParams();
      datos.append("nombre", nombre);
      datos.append("codigo", codigo);
      datos.append("descripcion", descripcion);

      fetch(opciones.urlNuevaMateria, {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        body: datos,
      })
        .then(function (respuesta) {
          return respuesta.json().then(function (json) {
            return { ok: respuesta.ok, json: json };
          });
        })
        .then(function (resultado) {
          if (!resultado.ok || !resultado.json.exito) {
            mostrarErroresModal(cajaErrores, resultado.json.errores);
            return;
          }
          agregarOpcionMateria(resultado.json.id_materia, resultado.json.nombre, resultado.json.codigo);
          cerrarModalYLimpiar("modalNuevaMateria", ["inputNombreMateria", "inputCodigoMateria", "inputDescripcionMateria"], cajaErrores);
        })
        .catch(function () {
          mostrarErroresModal(cajaErrores, ["No se pudo conectar con el servidor. Intenta de nuevo."]);
        });
    });
  }

  if (btnGuardarEtiqueta) {
    btnGuardarEtiqueta.addEventListener("click", function () {
      const nombre = document.getElementById("inputNombreEtiqueta").value.trim();
      const cajaErrores = document.getElementById("erroresNuevaEtiqueta");

      const datos = new URLSearchParams();
      datos.append("nombre", nombre);

      fetch(opciones.urlNuevaEtiqueta, {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        body: datos,
      })
        .then(function (respuesta) {
          return respuesta.json().then(function (json) {
            return { ok: respuesta.ok, json: json };
          });
        })
        .then(function (resultado) {
          if (!resultado.ok || !resultado.json.exito) {
            mostrarErroresModal(cajaErrores, resultado.json.errores);
            return;
          }
          agregarOpcionEtiqueta(resultado.json.id_etiqueta, resultado.json.nombre);
          cerrarModalYLimpiar("modalNuevaEtiqueta", ["inputNombreEtiqueta"], cajaErrores);
        })
        .catch(function () {
          mostrarErroresModal(cajaErrores, ["No se pudo conectar con el servidor. Intenta de nuevo."]);
        });
    });
  }

  function mostrarErroresModal(cajaErrores, errores) {
    if (!cajaErrores) return;
    cajaErrores.innerHTML = (errores || ["Ocurrió un error inesperado."]).join("<br>");
    cajaErrores.classList.remove("d-none");
  }

  function cerrarModalYLimpiar(idModal, idsCampos, cajaErrores) {
    idsCampos.forEach(function (id) {
      const campo = document.getElementById(id);
      if (campo) campo.value = "";
    });
    if (cajaErrores) cajaErrores.classList.add("d-none");

    const elementoModal = document.getElementById(idModal);
    const instancia = bootstrap.Modal.getOrCreateInstance(elementoModal);
    instancia.hide();
  }

  function agregarOpcionMateria(idMateria, nombre, codigo) {
    const select = document.getElementById("selectMateria");
    if (!select) return;

    const yaExiste = Array.from(select.options).some(function (opcion) {
      return opcion.value === String(idMateria);
    });
    if (!yaExiste) {
      const nuevaOpcion = document.createElement("option");
      nuevaOpcion.value = idMateria;
      nuevaOpcion.textContent = `${nombre} (${codigo})`;
      select.appendChild(nuevaOpcion);
    }
    select.value = idMateria;
  }

  function agregarOpcionEtiqueta(idEtiqueta, nombre) {
    const contenedor = document.getElementById("listaEtiquetas");
    if (!contenedor) return;

    const mensajeSinEtiquetas = document.getElementById("sinEtiquetas");
    if (mensajeSinEtiquetas) mensajeSinEtiquetas.remove();

    const checkboxExistente = document.getElementById(`etq${idEtiqueta}`);
    if (checkboxExistente) {
      checkboxExistente.checked = true;
      return;
    }

    const contenedorCheck = document.createElement("div");
    contenedorCheck.className = "form-check";
    contenedorCheck.innerHTML = `
      <input class="form-check-input" type="checkbox" name="etiquetas" value="${idEtiqueta}" id="etq${idEtiqueta}" checked>
      <label class="form-check-label small" for="etq${idEtiqueta}">${nombre}</label>
    `;
    contenedor.appendChild(contenedorCheck);
  }
}

/**
 * Muestra un contador de caracteres restantes en los campos de
 * texto largo (por ejemplo, la descripción de un documento).
 */
function inicializarContadorDeCaracteres() {
  const areas = document.querySelectorAll("textarea[maxlength]");
  areas.forEach(function (area) {
    const maximo = area.getAttribute("maxlength");
    const contador = document.createElement("div");
    contador.className = "form-text text-end";
    contador.textContent = `0 / ${maximo}`;
    area.parentElement.appendChild(contador);

    area.addEventListener("input", function () {
      contador.textContent = `${area.value.length} / ${maximo}`;
    });
  });
}
