"""Resumen de métricas para la triada."""
import pandas as pd

from src.fge_reporte.common.funnel import calcular_metricas_embudo


def generar_resumen_triada(df: pd.DataFrame, periodos: list[tuple]) -> dict:
    resumen = {"General": calcular_metricas_embudo(df, periodos)}
    for tipo in sorted(df["tipo_triada"].unique()):
        resumen[tipo] = calcular_metricas_embudo(df[df["tipo_triada"] == tipo], periodos)
    return resumen
