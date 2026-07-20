-- ============================================================
-- Migración incremental — Mejoras de administración de usuarios,
-- solicitudes de docente y último acceso.
--
-- Ejecutar SOLO si tu base de datos "repositorio_academico" ya
-- existía antes de estas mejoras. Si vas a instalar el proyecto
-- desde cero, no necesitas este archivo: schema.sql ya incluye
-- estos cambios.
-- ============================================================

USE repositorio_academico;

-- Nueva columna para registrar el último inicio de sesión
ALTER TABLE usuarios
    ADD COLUMN ultimo_acceso DATETIME NULL AFTER activo;

-- Nueva tabla de solicitudes de docente
CREATE TABLE IF NOT EXISTS solicitudes_docente (
    id_solicitud     INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario       INT NOT NULL,
    fecha_solicitud  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estado           VARCHAR(20) NOT NULL DEFAULT 'pendiente'
                     CHECK (estado IN ('pendiente','aprobada','rechazada')),
    fecha_resolucion DATETIME NULL,
    CONSTRAINT fk_solicitud_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_solicitud_usuario (id_usuario)
) ENGINE=InnoDB;
