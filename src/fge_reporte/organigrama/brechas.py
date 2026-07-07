"""Enriquecimiento de brechas de correo de área (organigrama)."""
import pandas as pd

from config import INPUTS_DIR
from src.fge_reporte.common.text import normalizar_nombre, normalizar_token
from src.fge_reporte.estructura.analyzer import inferir_org_unit_path
from src.fge_reporte.estructura.crosswalk_v2 import cargar_registros_v2
from src.fge_reporte.estructura.loader import cargar_estructura_rrhh
from src.fge_reporte.organigrama.consolidado.estructura import extraer_correos, normalizar_email_institucional


def _propuesta_v2_por_unidad(registros_v2: list[dict]) -> dict[str, str]:
    """Mapa unidad normalizada → primer correo de área propuesto en V2."""
    from src.fge_reporte.organigrama.email_classifier import clasificar_correo

    indice_nominales: dict[str, str] = {}
    mapa: dict[str, str] = {}

    for reg in registros_v2:
        partes = [
            reg.get("unidad_responsable"),
            reg.get("unidad_ejecutora"),
            reg.get("unidad_informante"),
            reg.get("unidad_final"),
        ]
        unidad = next((str(p).strip() for p in reversed(partes) if p and str(p).strip()), "")
        if not unidad:
            continue
        key = normalizar_token(unidad)
        if key in mapa:
            continue
        tokens = {key} if len(key) >= 4 else set()
        for correo_raw in extraer_correos(reg):
            email = normalizar_email_institucional(correo_raw)
            if not email or "@" not in email:
                continue
            local = email.split("@")[0]
            clasif, _, _ = clasificar_correo(local, indice_nominales, tokens)
            if clasif == "area":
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
        propuestas = _propuesta_v2_por_unidad(cargar_registros_v2(INPUTS_DIR))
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
