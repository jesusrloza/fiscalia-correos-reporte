"""Enriquecimiento de brechas de correo de área (organigrama)."""
import pandas as pd

from config import INPUTS_DIR
from src.fge_reporte.common.text import normalizar_token
from src.fge_reporte.estructura.analyzer import inferir_org_unit_path
from src.fge_reporte.estructura.loader import cargar_estructura_rrhh
from src.fge_reporte.organigrama.email_parser import extraer_correos, normalizar_email_institucional
from src.fge_reporte.organigrama.loader import cargar_organigrama


def _propuesta_por_unidad(df_org: pd.DataFrame) -> dict[str, str]:
    """Mapa unidad normalizada → primer correo de la columna Propuestas."""
    mapa: dict[str, str] = {}
    for _, row in df_org.iterrows():
        partes = [
            row.get("unidad_responsable"),
            row.get("unidad_ejecutora"),
            row.get("unidad_informante"),
            row.get("unidad_final"),
        ]
        unidad = next((str(p).strip() for p in reversed(partes) if p and str(p).strip()), "")
        if not unidad:
            continue
        key = normalizar_token(unidad)
        if key in mapa:
            continue
        for correo_raw in extraer_correos(row.get("propuestas") or ""):
            email = normalizar_email_institucional(correo_raw)
            if email and "@" in email:
                mapa[key] = email
                break
    return mapa


def _titulares_estructura() -> dict[str, str]:
    try:
        df = cargar_estructura_rrhh(INPUTS_DIR)
    except FileNotFoundError:
        return {}
    out = {}
    for _, row in df.iterrows():
        centro = normalizar_token(str(row.get("centro", "")))
        if centro and row.get("nombre_completo"):
            out[centro] = str(row["nombre_completo"])
    return out


def enriquecer_sin_correo_area(df: pd.DataFrame, df_gw: pd.DataFrame) -> pd.DataFrame:
    """Agrega columnas operativas a unidades sin correo de área."""
    if df.empty:
        return df

    try:
        df_org = cargar_organigrama(INPUTS_DIR)
        propuestas = _propuesta_por_unidad(df_org)
    except FileNotFoundError:
        propuestas = {}
    titulares = _titulares_estructura()

    filas = []
    for _, row in df.iterrows():
        r = row.to_dict()
        unidad = str(r.get("unidad_efectiva", ""))
        key = normalizar_token(unidad)
        propuesta = propuestas.get(key, "")
        r["correo_propuesto"] = propuesta
        r["org_unit_path_sugerido"] = inferir_org_unit_path(df_gw, unidad) or ""
        r["titular_rrhh"] = titulares.get(key, "")

        tiene_nominal = bool(str(r.get("correos_nominal", "")).strip())
        if propuesta:
            r["accion_sugerida"] = "crear"
            r["estado_gw"] = "no_existe"
        elif tiene_nominal:
            r["accion_sugerida"] = "corregir_ou"
            r["estado_gw"] = "existe_nominal_solo"
        else:
            r["accion_sugerida"] = "revisar_manual"
            r["estado_gw"] = "no_existe"

        filas.append(r)

    return pd.DataFrame(filas)
