"""Regresión: métricas de cobertura organigrama son consistentes."""
import pandas as pd

from src.fge_reporte.common.funnel import calcular_metricas_embudo
from src.fge_reporte.organigrama.analyzer import generar_resumen_organigrama, metricas_cobertura_area


def test_metricas_cobertura_pct_coherente():
    df = pd.DataFrame({
        "tiene_correo_area": [True, True, False, False],
        "solo_nominal": [False, False, True, False],
    })
    m = metricas_cobertura_area(df)
    assert m["total_unidades"] == 4
    assert m["con_correo_area"] == 2
    assert m["pct_correo_area"] == 50.0
    assert m["sin_correo_area"] == 2


def test_embudo_pct_acceso_coherente():
    periodos = [("Última semana", 7), ("Último mes", 30)]
    df = pd.DataFrame({
        "tiene_correo": [True, True, True, False],
        "ha_accedido": [True, True, False, False],
        "periodo_acceso": ["Última semana", "Último mes", "Sin acceso", "Sin acceso"],
    })
    m = calcular_metricas_embudo(df, periodos)
    assert m["total"] == 4
    assert m["con_correo"] == 3
    assert m["con_acceso"] == 2
    assert m["pct_acceso_de_correo"] == round(2 / 3 * 100, 1)
    assert m["pct_acceso"] == round(2 / 4 * 100, 1)


def test_resumen_organigrama_incluye_ur_por_nivel_efectivo():
    periodos = [("Última semana", 7)]
    df = pd.DataFrame({
        "nivel": ["UR", "UR", "UE", "UI"],
        "nivel_renglon": ["UF", "UF", "UE", "UI"],
        "tiene_correo": [True, False, True, True],
        "ha_accedido": [True, False, True, False],
        "periodo_acceso": ["Última semana", "Sin acceso", "Última semana", "Sin acceso"],
    })
    resumen = generar_resumen_organigrama(df, periodos)
    assert "UR" in resumen
    assert resumen["UR"]["total"] == 2
    assert resumen["UE"]["total"] == 1
    assert resumen["UI"]["total"] == 1

