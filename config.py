"""Configuración central del sistema de reporteo."""
from pathlib import Path
from datetime import datetime
import json

# ── Rutas ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
INPUTS_DIR = BASE_DIR / "inputs"
INPUTS_GW_DIR = INPUTS_DIR / "google_workspace"
INPUTS_RRHH_DIR = INPUTS_DIR / "rrhh"
INPUTS_ORGANIGRAMA_DIR = INPUTS_DIR / "organigrama"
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
OUTPUTS_GW_DIR = OUTPUTS_DIR / "google_workspace"

# Nombres de archivos de entrada (None = auto-detectar)
RRHH_FILE = None
RRHH_PERSONAL_FILE = "PERSONAL ACTIVO.xlsx"
RRHH_PERSONAL_FILE_LEGACY = "UsuariosActivos RH.xlsx"
RRHH_PERSONAL_FILE_V2 = "PERSONAL ACTIVO.xlsx"  # alias
RRHH_REFERENCIA_SUBDIR = "referencia"
RRHH_REFERENCIA_FILE = "personal_referencia.xlsx"
RRHH_ARCHIVO_SUBDIR = "archivo"
USER_DOWNLOAD_FILE = None
ORGANIGRAMA_FILE = "FGE_Correos_Organigrama_Consolidado_v5.xlsx"
ESTRUCTURA_FILE = None
ESTRUCTURA_RRHH_FILE = "ESTRUCTURA.xlsx"
PUESTOS_ESTRUCTURA_CONFIG = "config/puestos_estructura.json"
POLITICAS_CORREO_CONFIG = "config/politicas_correo.json"
REPORTES_CONFIG = "config/reportes.yaml"
NOMBRE_EXCEL_INFRACTORES = "infractores_politicas.xlsx"
NOMBRE_CSV_CORRECCION_MASIVA_GW = "correccion_masiva_gw.csv"

# ── Filtros RRHH ───────────────────────────────────────
SOLO_ACTIVOS = True
COLUMNA_ESTATUS = "Estatus"
VALOR_ACTIVO = "Activo"
RRHH_HEADER_ROW = 6

# ── Organigrama ────────────────────────────────────────
ORGANIGRAMA_NIVEL = "UI"
NIVELES_ORGANIGRAMA = ("UR", "UE", "UI", "UF")


def _load_dominio(name: str) -> dict:
    path = BASE_DIR / "config" / "dominio" / name
    with open(path, encoding="utf-8") as f:
        return json.load(f)


_clasif = _load_dominio("clasificacion_correos.json")
_triada = _load_dominio("triada.json")
_umbrales = _load_dominio("umbrales.json")

DOMINIOS_INSTITUCIONALES = _clasif["dominios_institucionales"]
PALABRAS_CLAVE_CORREO_AREA = _clasif["palabras_clave_correo_area"]
ETIQUETAS_DISPLAY_AREA = set(_clasif.get("etiquetas_display_area", []))
LOCALES_GEOGRAFICOS_AREA = _clasif["locales_geograficos_area"]
ACRONIMOS_INSTITUCIONALES_AREA = set(_clasif["acronimos_institucionales_area"])
EXCEPCIONES_CORREO_AREA = _clasif["excepciones_correo_area"]
SUFIJOS_ROL_NOMINAL = set(_clasif["sufijos_rol_nominal"])

PATRONES_TRIADA = _triada["patrones_triada"]
EXCLUSIONES_PUESTO = _triada["exclusiones_puesto"]

UMBRAL_MATCHING = _umbrales["umbral_matching"]
UMBRAL_DUDOSO = _umbrales["umbral_dudoso"]
UMBRAL_APELLIDO = _umbrales["umbral_apellido"]
UMBRAL_CROSSWALK_UNIDAD = _umbrales["umbral_cruce_unidad"]
ORG_UNIT_PATH_DEFAULT = _umbrales["org_unit_path_default"]
PASSWORD_TEMPORAL_DEFAULT = _umbrales["password_temporal_default"]
PERIODOS_ACCESO = [tuple(p) for p in _umbrales["periodos_acceso"]]

# ── Reportes Triada ────────────────────────────────────
NOMBRE_EXCEL_CRUCE = "cruce_bases_triada.xlsx"
NOMBRE_EXCEL_ANALISIS = "reporte_analisis_triada.xlsx"
NOMBRE_DUDOSOS = "cruce_dudoso.xlsx"


def nombre_pdf_triada(fecha: datetime | None = None) -> str:
    fecha = fecha or datetime.now()
    return f"reporte_triada_{fecha.strftime('%Y%m%d')}.pdf"


nombre_pdf = nombre_pdf_triada

NOMBRE_EXCEL_INVENTARIO_GW = "inventario_correos.xlsx"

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
