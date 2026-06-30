"""Configuración central del sistema de reporteo."""
from pathlib import Path
from datetime import datetime

# ── Rutas ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
INPUTS_DIR = BASE_DIR / "inputs"
OUTPUTS_DIR = BASE_DIR / "outputs"

# Nombres de archivos de entrada (el usuario puede cambiarlos)
RRHH_FILE = None          # None = auto-detectar primer .xlsx en inputs/
USER_DOWNLOAD_FILE = None  # None = auto-detectar primer .csv en inputs/

# ── Filtros RRHH ───────────────────────────────────────
SOLO_ACTIVOS = True
COLUMNA_ESTATUS = "Estatus"
VALOR_ACTIVO = "Activo"

# Fila donde empiezan los datos reales (0-indexed, después de logos)
RRHH_HEADER_ROW = 6  # fila 7 en Excel (0-indexed = 6)

# ── Identificación de la Triada ────────────────────────
# Patrones que debe CONTENER el campo Puesto (case-insensitive)
PATRONES_TRIADA = {
    "PDI": ["POLICÍA DE INVESTIGACIÓN", "POLICIA DE INVESTIGACION"],
    "Perito": ["PERITO"],
    "MP": ["MINISTERIO PÚBLICO", "MINISTERIO PUBLICO"],
}

# Puestos a EXCLUIR aunque contengan los patrones anteriores
EXCLUSIONES_PUESTO = [
    "COORDINADOR", "DIRECTOR", "TITULAR", "SUBDIRECTOR",
    "JEFE", "SUBCOORDINACIÓN", "SUBCOORDINACION",
    "SECRETARIO", "VISITADOR", "COMANDANTE",
]

# ── Fuzzy Matching ─────────────────────────────────────
UMBRAL_MATCHING = 85    # % mínimo para considerar match válido
UMBRAL_DUDOSO = 70      # % mínimo para reportar match dudoso
UMBRAL_APELLIDO = 80    # % mínimo de similitud entre apellidos para aceptar match

# ── Períodos temporales para análisis de acceso ────────
# (etiqueta, días máximos desde última conexión)
PERIODOS_ACCESO = [
    ("Última semana", 7),
    ("Último mes", 30),
    ("Últimos 6 meses", 180),
    ("Último año", 365),
    ("Más de un año", None),  # None = sin límite superior
]

# ── Reportes ───────────────────────────────────────────
NOMBRE_EXCEL_CRUCE = "cruce_bases_triada.xlsx"
NOMBRE_EXCEL_ANALISIS = "reporte_analisis_triada.xlsx"
def nombre_pdf(fecha: datetime | None = None) -> str:
    """Nombre del PDF de reporte triada con fecha de emisión (YYYYMMDD)."""
    fecha = fecha or datetime.now()
    return f"reporte_triada_{fecha.strftime('%Y%m%d')}.pdf"
NOMBRE_DUDOSOS = "matching_dudoso.xlsx"

# Fecha de referencia (None = usa datetime.now() al ejecutar)
FECHA_REFERENCIA = None
