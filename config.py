"""Configuración central del sistema de reporteo."""
from pathlib import Path
from datetime import datetime

# ── Rutas ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
INPUTS_DIR = BASE_DIR / "inputs"
INPUTS_GENERATED_DIR = INPUTS_DIR / "generated"
OUTPUTS_DIR = BASE_DIR / "outputs"
OUTPUTS_TRIADA_DIR = OUTPUTS_DIR / "triada"
OUTPUTS_ORGANIGRAMA_DIR = OUTPUTS_DIR / "organigrama"
OUTPUTS_ORGANIGRAMA_ERRORES_DIR = OUTPUTS_ORGANIGRAMA_DIR / "errores"

# Nombres de archivos de entrada (None = auto-detectar)
RRHH_FILE = None
USER_DOWNLOAD_FILE = None
ORGANIGRAMA_FILE = None
ESTRUCTURA_FILE = None
ESTRUCTURA_JSON_FILE = "estructura_fge.json"
NOMBRE_CONSOLIDADO_ORGANIGRAMA = "FGE_Correos_Organigrama_Consolidado_v4.xlsx"

# ── Filtros RRHH ───────────────────────────────────────
SOLO_ACTIVOS = True
COLUMNA_ESTATUS = "Estatus"
VALOR_ACTIVO = "Activo"
RRHH_HEADER_ROW = 6

# ── Organigrama ────────────────────────────────────────
ORGANIGRAMA_HEADER_ROW = 4
ORGANIGRAMA_NIVEL = "UI"  # UR | UE | UI | UF
NIVELES_ORGANIGRAMA = ("UR", "UE", "UI", "UF")
DOMINIOS_INSTITUCIONALES = [
    "fiscaliamichoacan.gob.mx",
    "comsoc.fiscaliamichoacan.gob.mx",
]

PALABRAS_CLAVE_CORREO_AREA = [
    "direccion", "coordinacion", "subd", "fiscalia", "vicefiscalia",
    "carpetas", "litigacion", "juridica", "administracion", "inteligencia",
    "transparencia", "auditoria", "instituto", "fiscalgeneral", "secretaria",
    "comunicacion", "vinculacion", "estadistica", "planeacion", "tramites",
    "peritos", "ministerio", "investigacion", "anticorrupcion", "archivo",
    "capacitacion", "atencion", "bienes", "cibernetica", "control",
    "finanzas", "informes", "litigacion", "normativa", "recursos",
    "servicios", "unidad", "fondos", "amparos", "analisis",
    # Términos funcionales validados en revisión manual
    "delitos", "denuncias", "juridico", "policia", "promocion", "contencioso",
    "patrimonio", "desarrollo", "innovacion", "tecnologias", "seguridad",
    "tortura", "trata", "vehiculos", "familiar", "sexuales", "adolecentes",
    "maltrato", "mandamientos", "evidencias", "extorsion", "feminicidios",
    "grupos", "justicia", "medidas", "seguimiento", "profesional", "victimas",
    "operaciones", "explosivos", "forense", "medicina", "asuntos", "subc",
]

LOCALES_GEOGRAFICOS_AREA = [
    "morelia", "huetamo", "jiquilpan", "coalcoman",
]

ACRONIMOS_INSTITUCIONALES_AREA = {
    "dgtipe", "dti", "dcil", "cmasc", "cjim", "dh", "fdh", "fedpn", "fecse",
    "fervt", "uecg", "vcie", "fai", "fvf", "fdpn", "uecs", "vai", "ev", "dev",
    "asuntosesp", "fecse", "cfg",
}

# Correos de área validados manualmente que el clasificador no puede inferir
# (p. ej. acrónimos ambiguos con patrón nominal). Clave: local-part sin dominio.
EXCEPCIONES_CORREO_AREA = {
    "droe": "Dirección de Reacción de Operaciones Estratégicas",
}

SUFIJOS_ROL_NOMINAL = {".mp", ".sp", ".fa", ".pdi", ".ai", ".ic", ".dj", ".fd", ".ft", ".fvf", ".cfg", ".dga", ".dgtipe", ".drh"}

# ── Identificación de la Triada ────────────────────────
PATRONES_TRIADA = {
    "PDI": ["POLICÍA DE INVESTIGACIÓN", "POLICIA DE INVESTIGACION"],
    "Perito": ["PERITO"],
    "MP": ["MINISTERIO PÚBLICO", "MINISTERIO PUBLICO"],
}

EXCLUSIONES_PUESTO = [
    "COORDINADOR", "DIRECTOR", "TITULAR", "SUBDIRECTOR",
    "JEFE", "SUBCOORDINACIÓN", "SUBCOORDINACION",
    "SECRETARIO", "VISITADOR", "COMANDANTE",
]

# ── Fuzzy Matching ─────────────────────────────────────
UMBRAL_MATCHING = 85
UMBRAL_DUDOSO = 70
UMBRAL_APELLIDO = 80

# ── Períodos temporales para análisis de acceso ────────
PERIODOS_ACCESO = [
    ("Última semana", 7),
    ("Último mes", 30),
    ("Últimos 6 meses", 180),
    ("Último año", 365),
    ("Más de un año", None),
]

# ── Reportes Triada ────────────────────────────────────
NOMBRE_EXCEL_CRUCE = "cruce_bases_triada.xlsx"
NOMBRE_EXCEL_ANALISIS = "reporte_analisis_triada.xlsx"
NOMBRE_DUDOSOS = "matching_dudoso.xlsx"


def nombre_pdf_triada(fecha: datetime | None = None) -> str:
    fecha = fecha or datetime.now()
    return f"reporte_triada_{fecha.strftime('%Y%m%d')}.pdf"


# Alias retrocompatible
nombre_pdf = nombre_pdf_triada

# ── Reportes Organigrama ───────────────────────────────
NOMBRE_EXCEL_CRUCE_ORGANIGRAMA = "cruce_organigrama.xlsx"
NOMBRE_EXCEL_CLASIFICADOS = "correos_clasificados.xlsx"
NOMBRE_EXCEL_ANALISIS_ORGANIGRAMA = "reporte_analisis_organigrama.xlsx"
NOMBRE_EXCEL_SIN_CORREO_AREA = "sin_correo_area.xlsx"
NOMBRE_EXCEL_CORREO_SIN_ACCESO = "correo_area_sin_acceso.xlsx"


def nombre_pdf_organigrama(fecha: datetime | None = None) -> str:
    fecha = fecha or datetime.now()
    return f"reporte_organigrama_{fecha.strftime('%Y%m%d')}.pdf"


FECHA_REFERENCIA = None
