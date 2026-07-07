"""Análisis de cobertura de correos de área para estructura RRHH."""
import pandas as pd

from config import DOMINIOS_INSTITUCIONALES
from src.fge_reporte.common.gw_loader import indice_gw_por_email
from src.fge_reporte.common.text import normalizar_token
from src.fge_reporte.organigrama.email_classifier import (
    clasificar_correo,
    construir_indice_nominales_gw,
)
from src.fge_reporte.organigrama.consolidado.estructura import normalizar_email_institucional


def _tokens_centro(centro: str, adscripcion: str) -> set[str]:
    tokens = set()
    for texto in (centro, adscripcion):
        if not texto:
            continue
        norm = normalizar_token(texto)
        if len(norm) >= 4:
            tokens.add(norm)
        for parte in str(texto).lower().replace(".", " ").split():
            t = normalizar_token(parte)
            if len(t) >= 4:
                tokens.add(t)
    return tokens


def _es_institucional(email: str) -> bool:
    if not email or "@" not in email:
        return False
    dominio = email.split("@", 1)[1].lower()
    return any(dominio == d or dominio.endswith("." + d) for d in DOMINIOS_INSTITUCIONALES)


def _correos_area_gw_centro(
    df_gw: pd.DataFrame,
    indice_nominales: dict[str, str],
    tokens_centro: set[str],
) -> list[str]:
    encontrados = []
    for _, row in df_gw.iterrows():
        email = str(row.get("email", "")).lower().strip()
        if not _es_institucional(email):
            continue
        local = email.split("@")[0]
        clasif, _, _ = clasificar_correo(local, indice_nominales, tokens_centro)
        if clasif != "area":
            continue
        dept = str(row.get("department", "") or "").lower()
        org = str(row.get("org_unit_path", "") or "").lower()
        texto_gw = f"{local} {dept} {org}"
        if tokens_centro and any(t in normalizar_token(texto_gw) for t in tokens_centro):
            encontrados.append(email)
        elif not tokens_centro:
            encontrados.append(email)
    return list(dict.fromkeys(encontrados))


def inferir_org_unit_path(df_gw: pd.DataFrame, adscripcion: str) -> str | None:
    if "org_unit_path" not in df_gw.columns or not adscripcion:
        return None
    ad_norm = normalizar_token(adscripcion)
    candidatos = []
    for _, row in df_gw.iterrows():
        org = str(row.get("org_unit_path", "") or "")
        dept = str(row.get("department", "") or "")
        texto = normalizar_token(f"{org} {dept}")
        if ad_norm and ad_norm in texto:
            candidatos.append(org)
    if not candidatos:
        vals = df_gw["org_unit_path"].dropna()
        if vals.empty:
            return None
        return vals.mode().iloc[0] if not vals.mode().empty else vals.iloc[0]
    from collections import Counter
    return Counter(candidatos).most_common(1)[0][0]


def analizar_cobertura(df: pd.DataFrame, df_gw: pd.DataFrame) -> pd.DataFrame:
    """Enriquece filas con clasificación, verificación GW y estado final."""
    indice_gw = indice_gw_por_email(df_gw)
    indice_nominales = construir_indice_nominales_gw(df_gw)
    registros = []

    for _, row in df.iterrows():
        correo = row.get("correo_propuesto")
        correo_norm = normalizar_email_institucional(correo) if correo else None
        tokens = _tokens_centro(str(row.get("centro", "")), str(row.get("adscripcion", "")))

        clasificacion = None
        confianza_clasif = None
        if correo_norm:
            local = correo_norm.split("@")[0]
            clasificacion, confianza_clasif, _ = clasificar_correo(local, indice_nominales, tokens)

        en_gw_propuesto = bool(correo_norm and correo_norm in indice_gw.index)
        correos_area_gw = _correos_area_gw_centro(df_gw, indice_nominales, tokens)
        en_gw_area = bool(correos_area_gw)
        correo_gw_referencia = correos_area_gw[0] if correos_area_gw else (correo_norm if en_gw_propuesto else None)

        org_path = inferir_org_unit_path(df_gw, str(row.get("adscripcion", "")))

        if row.get("crosswalk_estado") == "sin_match" or not correo_norm:
            estado = "sin_propuesta"
        elif clasificacion == "nominal":
            estado = "propuesta_nominal"
        elif en_gw_propuesto or en_gw_area:
            estado = "cubierto"
        elif clasificacion == "area":
            estado = "pendiente_crear"
        else:
            estado = "pendiente_crear" if clasificacion in ("area", "dudoso") else "propuesta_nominal"

        registros.append({
            **row.to_dict(),
            "correo_propuesto": correo_norm,
            "clasificacion_propuesta": clasificacion,
            "confianza_clasificacion": confianza_clasif,
            "en_gw": en_gw_propuesto or en_gw_area,
            "en_gw_propuesto": en_gw_propuesto,
            "correos_area_gw": "; ".join(correos_area_gw),
            "correo_gw_referencia": correo_gw_referencia,
            "org_unit_path_sugerido": org_path,
            "estado": estado,
        })

    return pd.DataFrame(registros)


def metricas_resumen(df: pd.DataFrame) -> dict:
    total = len(df)
    conteos = df["estado"].value_counts().to_dict() if total else {}
    crosswalk_ok = df["crosswalk_estado"].isin(["exacto", "fuzzy"]).sum() if "crosswalk_estado" in df.columns else 0
    return {
        "total_unidades": total,
        "pendiente_crear": conteos.get("pendiente_crear", 0),
        "sin_propuesta": conteos.get("sin_propuesta", 0),
        "cubierto": conteos.get("cubierto", 0),
        "propuesta_nominal": conteos.get("propuesta_nominal", 0),
        "pct_crosswalk": round(crosswalk_ok / total * 100, 1) if total else 0,
    }


def resumen_por_dimension(df: pd.DataFrame, columna: str) -> pd.DataFrame:
    if df.empty or columna not in df.columns:
        return pd.DataFrame()
    filas = []
    for valor, grupo in df.groupby(columna):
        m = metricas_resumen(grupo)
        filas.append({
            columna: valor,
            "total": m["total_unidades"],
            "pendiente_crear": m["pendiente_crear"],
            "sin_propuesta": m["sin_propuesta"],
            "cubierto": m["cubierto"],
            "propuesta_nominal": m["propuesta_nominal"],
        })
    return pd.DataFrame(filas)
