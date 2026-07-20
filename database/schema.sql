-- ============================================================
-- Repositorio Académico Inteligente
-- Esquema de Base de Datos - MySQL 8
-- Diseño en Tercera Forma Normal (3FN)
-- ============================================================

CREATE DATABASE IF NOT EXISTS repositorio_academico
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE repositorio_academico;

-- ------------------------------------------------------------
-- Tabla: roles
-- Reemplaza el uso de ENUM para el campo rol del usuario.
-- ------------------------------------------------------------
CREATE TABLE roles (
    id_rol      INT AUTO_INCREMENT PRIMARY KEY,
    nombre_rol  VARCHAR(30) NOT NULL UNIQUE,
    descripcion VARCHAR(150) NULL
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- Tabla: usuarios
-- ------------------------------------------------------------
CREATE TABLE usuarios (
    id_usuario     INT AUTO_INCREMENT PRIMARY KEY,
    id_rol         INT NOT NULL,
    nombre         VARCHAR(100) NOT NULL,
    email          VARCHAR(150) NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    fecha_registro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    activo         TINYINT(1) NOT NULL DEFAULT 1,
    ultimo_acceso  DATETIME NULL,
    CONSTRAINT fk_usuarios_rol
        FOREIGN KEY (id_rol) REFERENCES roles(id_rol)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    INDEX idx_usuarios_email (email)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- Tabla: materias
-- ------------------------------------------------------------
CREATE TABLE materias (
    id_materia         INT AUTO_INCREMENT PRIMARY KEY,
    nombre             VARCHAR(120) NOT NULL,
    codigo             VARCHAR(20) NOT NULL UNIQUE,
    descripcion        VARCHAR(255) NULL,
    id_usuario_creador INT NOT NULL,
    fecha_creacion     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_materias_usuario
        FOREIGN KEY (id_usuario_creador) REFERENCES usuarios(id_usuario)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    INDEX idx_materias_nombre (nombre)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- Tabla: documentos
-- ------------------------------------------------------------
CREATE TABLE documentos (
    id_documento            INT AUTO_INCREMENT PRIMARY KEY,
    id_materia              INT NOT NULL,
    id_usuario              INT NOT NULL,
    titulo                  VARCHAR(150) NOT NULL,
    descripcion             VARCHAR(255) NULL,
    nombre_archivo_original VARCHAR(255) NOT NULL,
    nombre_archivo_sistema  VARCHAR(255) NOT NULL UNIQUE,
    extension               VARCHAR(10) NOT NULL,
    tamano_bytes            BIGINT NOT NULL,
    ruta_almacenamiento     VARCHAR(500) NOT NULL,
    fecha_subida            DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    descargas_totales       INT NOT NULL DEFAULT 0,
    CONSTRAINT fk_documentos_materia
        FOREIGN KEY (id_materia) REFERENCES materias(id_materia)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_documentos_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    INDEX idx_documentos_titulo (titulo),
    INDEX idx_documentos_materia (id_materia)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- Tabla: etiquetas
-- ------------------------------------------------------------
CREATE TABLE etiquetas (
    id_etiqueta INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(50) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- Tabla intermedia: documento_etiqueta (relación N:M)
-- ------------------------------------------------------------
CREATE TABLE documento_etiqueta (
    id_documento INT NOT NULL,
    id_etiqueta  INT NOT NULL,
    PRIMARY KEY (id_documento, id_etiqueta),
    CONSTRAINT fk_docetq_documento
        FOREIGN KEY (id_documento) REFERENCES documentos(id_documento)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_docetq_etiqueta
        FOREIGN KEY (id_etiqueta) REFERENCES etiquetas(id_etiqueta)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- Tabla: historial_descargas
-- Fuente de verdad de las descargas (auditoría básica).
-- ------------------------------------------------------------
CREATE TABLE historial_descargas (
    id_descarga    INT AUTO_INCREMENT PRIMARY KEY,
    id_documento   INT NOT NULL,
    id_usuario     INT NOT NULL,
    fecha_descarga DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ip_origen      VARCHAR(45) NULL,
    CONSTRAINT fk_historial_documento
        FOREIGN KEY (id_documento) REFERENCES documentos(id_documento)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_historial_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    INDEX idx_historial_documento (id_documento)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- Tabla: solicitudes_docente
-- Registra las solicitudes de estudiantes para pasar a rol
-- "docente". Se conserva el historial completo (pendiente,
-- aprobada, rechazada) en vez de sobrescribir un único estado.
-- ------------------------------------------------------------
CREATE TABLE solicitudes_docente (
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
