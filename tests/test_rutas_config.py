"""Tests de rutas y configuración del repositorio."""
from pathlib import Path

import config


def test_rutas_inputs_categorias():
    assert config.INPUTS_GW_DIR == config.INPUTS_DIR / "google_workspace"
    assert config.INPUTS_RRHH_DIR == config.INPUTS_DIR / "rrhh"
    assert config.INPUTS_ORGANIGRAMA_DIR == config.INPUTS_DIR / "organigrama"
    assert config.INPUTS_GW_DIR.name == "google_workspace"
    assert config.INPUTS_RRHH_DIR.name == "rrhh"
    assert config.INPUTS_ORGANIGRAMA_DIR.name == "organigrama"


def test_rutas_outputs_intermedios():
    assert config.OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR == (
        config.OUTPUTS_DIR / "intermedios" / "organigrama"
    )
    assert config.OUTPUTS_POLITICAS_DIR == config.OUTPUTS_DIR / "politicas"
    assert config.OUTPUTS_GW_DIR == config.OUTPUTS_DIR / "google_workspace"


def test_nombres_csv():
    assert config.nombre_csv_carga_masiva_gw().startswith("carga_masiva_gw_")
    assert config.nombre_csv_correccion_masiva_gw().startswith("correccion_masiva_gw_")


def test_politicas_config_existe():
    ruta = Path(__file__).resolve().parents[1] / config.POLITICAS_CORREO_CONFIG
    assert ruta.exists()
