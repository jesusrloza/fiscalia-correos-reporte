"""Tests del refactor modular."""
import pandas as pd
import pytest

from src.fge_reporte.core.config_loader import cargar_config, validar_schema
from src.fge_reporte.core.dependency_graph import resolver_orden
from src.fge_reporte.core.rules import evaluar_condicion, filtrar_dataframe
from src.fge_reporte.core.personal_activo_adapter import normalizar_personal_activo
from src.fge_reporte.core.i18n_columnas import traducir_estado_cruce, COLUMNAS_ES


def test_cargar_config_reportes():
    config = cargar_config()
    assert config.version == 1
    assert len(config.reportes) >= 20
    ids = {r.id for r in config.reportes}
    assert "triada_cruce" in ids
    assert "estructura_duplicados_persona" in ids
    assert "inventario_gw" in ids


def test_validar_schema_sin_errores():
    config = cargar_config()
    errores = validar_schema(config)
    assert errores == []


def test_resolver_orden_topologico():
    config = cargar_config()
    orden = resolver_orden(config)
    assert orden.index("organigrama_clasificados") < orden.index("organigrama_cruce")
    assert orden.index("estructura_cruce") < orden.index("estructura_pendientes")


def test_resolver_orden_solo_subset():
    config = cargar_config()
    orden = resolver_orden(config, solo_ids=["triada_cruce"])
    assert "triada_cruce" in orden
    assert "triada_resumen" in orden or "rrhh_personal" not in orden


def test_reglas_all_any():
    row = pd.Series({"cantidad_correos_nominales": 2, "es_triada": False})
    node = {
        "any": [
            {"field": "cantidad_correos_nominales", "op": "gt", "value": 1},
            {"field": "es_triada", "op": "eq", "value": True},
        ]
    }
    assert evaluar_condicion(row, node) is True


def test_filtrar_dataframe_reglas():
    df = pd.DataFrame({"x": [1, 2, 3]})
    out = filtrar_dataframe(df, {"filter": {"field": "x", "op": "gt", "value": 1}})
    assert list(out["x"]) == [2, 3]


def test_personal_activo_normaliza_area():
    df = pd.DataFrame({
        "adscripcion": ["FISCALÍA REGIONAL"],
        "puesto": ["MINISTERIO PÚBLICO"],
        "curp": ["ABCD123456HDFRRR09"],
        "estatus": ["Activo"],
        "localidad": ["MORELIA"],
    })
    out = normalizar_personal_activo(df)
    assert "area" in out.columns or "Área" in out.columns
    assert "Región" in out.columns
    assert out.iloc[0]["Región"] == "MORELIA"


def test_i18n_estado_cruce():
    assert traducir_estado_cruce("fuzzy") == "aproximado"
    assert traducir_estado_cruce("sin_match") == "sin_cruce"
    assert COLUMNAS_ES["crosswalk_estado"] == "Estado del cruce"
