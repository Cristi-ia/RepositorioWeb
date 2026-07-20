"""
Módulo independiente de generación de estadísticas básicas.

Se conecta directamente a la base de datos (sin pasar por Flask) y
genera un reporte de texto con métricas clave del sistema. Puede
ejecutarse manualmente o programarse junto al respaldo automático.

Uso manual:
    python backup/estadisticas.py
"""

import os
import sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.conexion import ejecutar_consulta

CARPETA_REPORTES = os.path.dirname(os.path.abspath(__file__))


def generar_estadisticas():
    ahora = datetime.now()

    total_usuarios, _ = ejecutar_consulta("SELECT COUNT(*) AS total FROM usuarios", obtener_uno=True)
    total_documentos, _ = ejecutar_consulta("SELECT COUNT(*) AS total FROM documentos", obtener_uno=True)

    documentos_por_materia, _ = ejecutar_consulta(
        """SELECT m.nombre AS materia, COUNT(d.id_documento) AS total
           FROM materias m
           LEFT JOIN documentos d ON d.id_materia = m.id_materia
           GROUP BY m.id_materia, m.nombre
           ORDER BY total DESC""",
        obtener_todos=True,
    )

    mas_descargados, _ = ejecutar_consulta(
        """SELECT titulo, descargas_totales
           FROM documentos
           ORDER BY descargas_totales DESC
           LIMIT 10""",
        obtener_todos=True,
    )

    lineas = []
    lineas.append("=" * 60)
    lineas.append("REPORTE DE ESTADÍSTICAS - Repositorio Académico Inteligente")
    lineas.append(f"Generado: {ahora.strftime('%Y-%m-%d %H:%M:%S')}")
    lineas.append("=" * 60)
    lineas.append("")
    lineas.append(f"Usuarios registrados: {(total_usuarios or {}).get('total', 0)}")
    lineas.append(f"Documentos totales:   {(total_documentos or {}).get('total', 0)}")
    lineas.append("")
    lineas.append("Documentos por materia:")
    for fila in (documentos_por_materia or []):
        lineas.append(f"  - {fila['materia']}: {fila['total']}")
    lineas.append("")
    lineas.append("Documentos más descargados:")
    for fila in (mas_descargados or []):
        lineas.append(f"  - {fila['titulo']}: {fila['descargas_totales']} descargas")
    lineas.append("")

    reporte_texto = "\n".join(lineas)

    carpeta_fecha = os.path.join(CARPETA_REPORTES, ahora.strftime("%Y-%m-%d"))
    os.makedirs(carpeta_fecha, exist_ok=True)
    ruta_reporte = os.path.join(carpeta_fecha, f"estadisticas_{ahora.strftime('%H%M%S')}.txt")

    with open(ruta_reporte, "w", encoding="utf-8") as archivo:
        archivo.write(reporte_texto)

    print(reporte_texto)
    print(f"\nReporte guardado en: {ruta_reporte}")
    return ruta_reporte


if __name__ == "__main__":
    generar_estadisticas()
