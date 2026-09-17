"""Tests del crosswalk ESTRUCTURA ↔ organigrama v5."""
import pandas as pd

from src.fge_reporte.estructura.crosswalk import aplicar_crosswalk, crosswalk_fila, _indice_nombres


def _registro(nombre, ap_pat, ap_mat, propuesta, ur="UR TEST", ue="UE TEST"):
    return {
        "nombre": nombre,
        "apellido_paterno": ap_pat,
        "apellido_materno": ap_mat,
        "unidad_responsable": ur,
        "unidad_ejecutora": ue,
        "unidad_informante": None,
        "unidad_final": None,
        "propuestas": propuesta,
        "correos_raw": "",
        "fila_excel": 10,
    }


def test_crosswalk_exacto_por_nombre_y_unidad():
    registros = [_registro("JUAN", "LOPEZ", "GARCIA", "direccion.test@fiscaliamichoacan.gob.mx", ue="CENTRO A")]
    indice = _indice_nombres(registros)
    row = pd.Series({
        "nombre_norm": "LOPEZ GARCIA JUAN",
        "centro": "CENTRO A",
        "adscripcion": "DIR A",
    })
    resultado = crosswalk_fila(row, indice, umbral_unidad=60)
    assert resultado["crosswalk_estado"] in ("exacto", "fuzzy")
    assert resultado["correo_propuesto"] == "direccion.test@fiscaliamichoacan.gob.mx"
    assert "alias_propuesto" not in resultado


def test_crosswalk_sin_match():
    registros = [_registro("OTRO", "PERSONA", "X", "x@fiscaliamichoacan.gob.mx")]
    indice = _indice_nombres(registros)
    row = pd.Series({
        "nombre_norm": "LOPEZ GARCIA JUAN",
        "centro": "CENTRO A",
        "adscripcion": "DIR A",
    })
    resultado = crosswalk_fila(row, indice)
    assert resultado["crosswalk_estado"] == "sin_match"
    assert resultado["correo_propuesto"] is None


def test_aplicar_crosswalk_dataframe():
    df = pd.DataFrame([{
        "nombre_norm": "LOPEZ GARCIA JUAN",
        "centro": "CENTRO A",
        "adscripcion": "DIR A",
        "puesto_canonico": "DIRECTOR DE ÁREA A",
    }])
    registros = [_registro("JUAN", "LOPEZ", "GARCIA", "area.centro@fiscaliamichoacan.gob.mx", ue="CENTRO A")]
    out = aplicar_crosswalk(df, registros=registros, umbral_unidad=60)
    assert "correo_propuesto" in out.columns
    assert out.iloc[0]["correo_propuesto"] == "area.centro@fiscaliamichoacan.gob.mx"
    assert "correos_organigrama" in out.columns
