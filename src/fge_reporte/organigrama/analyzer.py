"""Análisis de embudo y resúmenes del organigrama."""
import pandas as pd

from src.fge_reporte.common.funnel import analizar_embudo, calcular_metricas_embudo


def preparar_unidades_para_embudo(df_unidades: pd.DataFrame, fecha_ref, periodos) -> pd.DataFrame:
    df = df_unidades.copy()
    df["tiene_correo"] = df["tiene_correo_area"] & df["en_gw"]
    df["ha_accedido"] = df["ha_accedido"].fillna(False)
    df["email"] = df["correo_area_referencia"]
    df["last_sign_in"] = df.get("fecha_ultimo_acceso")
    return analizar_embudo(df, fecha_ref, periodos, col_email="email", col_sign_in="last_sign_in")


def _subset_nivel_jerarquico(df: pd.DataFrame, nivel: str) -> pd.DataFrame:
    """Filtra unidades para métricas de embudo por nivel jerárquico."""
    if nivel == "UR" and "nivel" in df.columns:
        return df[df["nivel"] == "UR"]
    col_nivel = "nivel_renglon" if "nivel_renglon" in df.columns else "nivel"
    return df[df[col_nivel] == nivel]


def generar_resumen_organigrama(df: pd.DataFrame, periodos: list[tuple]) -> dict:
    resumen = {"General": calcular_metricas_embudo(df, periodos)}
    for nivel in ("UR", "UE", "UI", "UF"):
        sub = _subset_nivel_jerarquico(df, nivel)
        if len(sub):
            resumen[nivel] = calcular_metricas_embudo(sub, periodos)

    if "unidad_responsable" in df.columns:
        for ur in sorted(df["unidad_responsable"].dropna().unique()):
            clave = f"UR::{ur}"
            resumen[clave] = calcular_metricas_embudo(df[df["unidad_responsable"] == ur], periodos)
    return resumen


def metricas_cobertura_area(df_por_unidad: pd.DataFrame) -> dict:
    total = len(df_por_unidad)
    con_area = int(df_por_unidad["tiene_correo_area"].sum())
    solo_nominal = int(df_por_unidad["solo_nominal"].sum())
    sin_area = total - con_area
    return {
        "total_unidades": total,
        "con_correo_area": con_area,
        "pct_correo_area": round(con_area / total * 100, 1) if total else 0,
        "solo_nominal": solo_nominal,
        "sin_correo_area": sin_area,
    }
