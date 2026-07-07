"""Configuración central del sistema de reporteo."""
from pathlib import Path
from datetime import datetime

# ── Rutas ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
INPUTS_DIR = BASE_DIR / "inputs"
INPUTS_GW_DIR = INPUTS_DIR / "google_workspace"
INPUTS_RRHH_DIR = INPUTS_DIR / "rrhh"
INPUTS_ORGANIGRAMA_DIR = INPUTS_DIR / "organigrama"
# Legacy (solo lectura con aviso; no escribir aquí)
INPUTS_LEGACY_RAW_DIR = INPUTS_DIR / "raw"
INPUTS_LEGACY_GENERATED_DIR = INPUTS_DIR / "generated"
OUTPUTS_DIR = BASE_DIR / "outputs"
OUTPUTS_INTERMEDIOS_DIR = OUTPUTS_DIR / "intermedios"
OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR = OUTPUTS_INTERMEDIOS_DIR / "organigrama"
OUTPUTS_TRIADA_DIR = OUTPUTS_DIR / "triada"
OUTPUTS_ORGANIGRAMA_DIR = OUTPUTS_DIR / "organigrama"
OUTPUTS_ORGANIGRAMA_ERRORES_DIR = OUTPUTS_ORGANIGRAMA_DIR / "errores"
OUTPUTS_ESTRUCTURA_DIR = OUTPUTS_DIR / "estructura"
OUTPUTS_ESTRUCTURA_DUPLICADOS_DIR = OUTPUTS_ESTRUCTURA_DIR / "duplicados"
OUTPUTS_POLITICAS_DIR = OUTPUTS_DIR / "politicas"

# Nombres de archivos de entrada (None = auto-detectar)
RRHH_FILE = None
RRHH_PERSONAL_FILE = "UsuariosActivos RH.xlsx"
USER_DOWNLOAD_FILE = None
ORGANIGRAMA_FILE = None
ESTRUCTURA_FILE = None
ESTRUCTURA_RRHH_FILE = "ESTRUCTURA.xlsx"
ESTRUCTURA_V2_FILE = "FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx"
PUESTOS_ESTRUCTURA_CONFIG = "config/puestos_estructura.json"
POLITICAS_CORREO_CONFIG = "config/politicas_correo.json"
ESTRUCTURA_JSON_FILE = "estructura_fge.json"
NOMBRE_CONSOLIDADO_ORGANIGRAMA = "FGE_Correos_Organigrama_Consolidado_v4.xlsx"
NOMBRE_EXCEL_INFRACTORES = "infractores_politicas.xlsx"
NOMBRE_CSV_CORRECCION_MASIVA_GW = "correccion_masiva_gw.csv"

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
UMBRAL_CROSSWALK_UNIDAD = 70

ORG_UNIT_PATH_DEFAULT = "/FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN"
PASSWORD_TEMPORAL_DEFAULT = "Temporal.12345"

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

# ── Reportes Estructura RRHH ───────────────────────────
NOMBRE_EXCEL_CORREOS_AREA_PENDIENTES = "correos_area_pendientes.xlsx"
NOMBRE_EXCEL_CRUCE_ESTRUCTURA = "cruce_estructura_gw.xlsx"
NOMBRE_CSV_CARGA_MASIVA_GW = "carga_masiva_gw.csv"
NOMBRE_EXCEL_DUPLICADOS_AREA = "duplicados_por_area.xlsx"
NOMBRE_EXCEL_DUPLICADOS_PERSONA = "duplicados_por_persona.xlsx"
NOMBRE_EXCEL_AREA_Y_NOMINAL = "estructura_area_y_nominal.xlsx"


def nombre_csv_carga_masiva_gw(fecha: datetime | None = None) -> str:
    fecha = fecha or datetime.now()
    return f"carga_masiva_gw_{fecha.strftime('%Y%m%d')}.csv"


def nombre_csv_correccion_masiva_gw(fecha: datetime | None = None) -> str:
    fecha = fecha or datetime.now()
    return f"correccion_masiva_gw_{fecha.strftime('%Y%m%d')}.csv"


def nombre_pdf_organigrama(fecha: datetime | None = None) -> str:
    fecha = fecha or datetime.now()
    return f"reporte_organigrama_{fecha.strftime('%Y%m%d')}.pdf"


FECHA_REFERENCIA = None
