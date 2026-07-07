"""Tests del analizador de cobertura de estructura."""
import pandas as pd

from src.fge_reporte.estructura.analyzer import analizar_cobertura, metricas_resumen


def test_estado_pendiente_crear():
    df = pd.DataFrame([{
        "centro": "CENTRO A",
        "adscripcion": "DIR A",
        "correo_propuesto": "direccion.centro.test@fiscaliamichoacan.gob.mx",
        "crosswalk_estado": "exacto",
        "puesto_canonico": "DIRECTOR DE ÁREA A",
        "nombre_completo": "LOPEZ GARCIA JUAN",
    }])
    df_gw = pd.DataFrame(columns=[
        "email", "first_name", "last_name", "nombre_completo_gw", "nombre_norm_gw", "local_part",
    ])
    out = analizar_cobertura(df, df_gw)
    assert out.iloc[0]["estado"] == "pendiente_crear"
    assert out.iloc[0]["en_gw"] == False


def test_estado_cubierto():
    df = pd.DataFrame([{
        "centro": "CENTRO A",
        "adscripcion": "DIR A",
        "correo_propuesto": "direccion.existente@fiscaliamichoacan.gob.mx",
        "crosswalk_estado": "exacto",
        "puesto_canonico": "DIRECTOR DE ÁREA A",
        "nombre_completo": "LOPEZ GARCIA JUAN",
    }])
    df_gw = pd.DataFrame([{
        "email": "direccion.existente@fiscaliamichoacan.gob.mx",
        "first_name": "Cuenta",
        "last_name": "Area",
        "nombre_completo_gw": "Cuenta Area",
        "nombre_norm_gw": "CUENTA AREA",
        "local_part": "direccion.existente",
        "department": "",
        "org_unit_path": "/FGE",
    }])
    out = analizar_cobertura(df, df_gw)
    assert out.iloc[0]["estado"] == "cubierto"
    assert out.iloc[0]["en_gw"] == True


def test_estado_sin_propuesta():
    df = pd.DataFrame([{
        "centro": "CENTRO X",
        "adscripcion": "DIR X",
        "correo_propuesto": None,
        "crosswalk_estado": "sin_match",
        "puesto_canonico": "SUBDIRECTOR A",
        "nombre_completo": "SIN MATCH",
    }])
    df_gw = pd.DataFrame(columns=[
        "email", "first_name", "last_name", "nombre_completo_gw", "nombre_norm_gw", "local_part",
    ])
    out = analizar_cobertura(df, df_gw)
    assert out.iloc[0]["estado"] == "sin_propuesta"


def test_metricas_resumen():
    df = pd.DataFrame({"estado": ["pendiente_crear", "cubierto", "sin_propuesta"], "crosswalk_estado": ["exacto", "exacto", "sin_match"]})
    m = metricas_resumen(df)
    assert m["total_unidades"] == 3
    assert m["pendiente_crear"] == 1
    assert m["cubierto"] == 1
