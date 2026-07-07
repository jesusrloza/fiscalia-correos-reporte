"""Tests del loader de ESTRUCTURA RRHH."""
import pandas as pd
import pytest

from src.fge_reporte.estructura.loader import agrupar_por_unidad, filtrar_por_config
from src.fge_reporte.estructura.puesto_config import (
    familia_puesto,
    normalizar_puesto,
    resolver_inclusion,
)


@pytest.fixture
def df_estructura_mini():
    return pd.DataFrame([
        {
            "categoria": 13118, "paterno": "LOPEZ", "materno": "GARCIA", "nombres": "JUAN",
            "adscripcion": "DIR A", "centro": "CENTRO A", "localidad": "MORELIA",
            "puesto": 'DIRECTOR ÁREA "A"', "curp": "CURP1",
            "puesto_canonico": "DIRECTOR DE ÁREA A",
            "nombre_completo": "LOPEZ GARCIA JUAN", "nombre_norm": "LOPEZ GARCIA JUAN",
            "nombre_para_match": "JUAN LOPEZ GARCIA", "nombre_norm_match": "JUAN LOPEZ GARCIA",
            "vacante": False, "id_renglon": 1,
        },
        {
            "categoria": 13120, "paterno": "MARTINEZ", "materno": "RUIZ", "nombres": "ANA",
            "adscripcion": "DIR A", "centro": "CENTRO B", "localidad": "MORELIA",
            "puesto": "SUBDIRECTOR A", "curp": "CURP2",
            "puesto_canonico": "SUBDIRECTOR A",
            "nombre_completo": "MARTINEZ RUIZ ANA", "nombre_norm": "MARTINEZ RUIZ ANA",
            "nombre_para_match": "ANA MARTINEZ RUIZ", "nombre_norm_match": "ANA MARTINEZ RUIZ",
            "vacante": False, "id_renglon": 2,
        },
        {
            "categoria": 13118, "paterno": "PEREZ", "materno": "DIAZ", "nombres": "LUIS",
            "adscripcion": "DIR A", "centro": "CENTRO A", "localidad": "MORELIA",
            "puesto": "DIRECTOR DE ÁREA A", "curp": "CURP3",
            "puesto_canonico": "DIRECTOR DE ÁREA A",
            "nombre_completo": "PEREZ DIAZ LUIS", "nombre_norm": "PEREZ DIAZ LUIS",
            "nombre_para_match": "LUIS PEREZ DIAZ", "nombre_norm_match": "LUIS PEREZ DIAZ",
            "vacante": False, "id_renglon": 3,
        },
    ])


def test_normalizar_puesto_variantes():
    assert normalizar_puesto('DIRECTOR ÁREA "A"') == "DIRECTOR DE ÁREA A"
    assert normalizar_puesto("DIRECTOR ÁREA A") == "DIRECTOR DE ÁREA A"


def test_familia_puesto_quita_sufijo_abc():
    assert familia_puesto("FISCAL ESPECIALIZADO B") == "FISCAL ESPECIALIZADO"
    assert familia_puesto("DIRECTOR GENERAL A") == "DIRECTOR GENERAL"
    assert familia_puesto("ENLACE ADMINISTRATIVO C") == "ENLACE ADMINISTRATIVO"
    assert familia_puesto("SUBDIRECTOR ESPECIALIZADO") == "SUBDIRECTOR ESPECIALIZADO"


def test_resolver_inclusion_por_familia():
    config = {
        "puestos": [
            {"puesto": "ENLACE ADMINISTRATIVO", "incluir": False},
            {"puesto": "DIRECTOR DE ÁREA", "incluir": True},
        ]
    }
    assert resolver_inclusion("ENLACE ADMINISTRATIVO A", config) is False
    assert resolver_inclusion("ENLACE ADMINISTRATIVO B", config) is False
    assert resolver_inclusion("DIRECTOR DE ÁREA B", config) is True


def test_resolver_inclusion_prefijo_largo():
    config = {
        "puestos": [
            {"puesto": "SUBDIRECTOR ESPECIALIZADO", "incluir": True},
            {"puesto": "SUBDIRECTOR", "incluir": False},
        ]
    }
    assert resolver_inclusion("SUBDIRECTOR ESPECIALIZADO", config) is True
    assert resolver_inclusion("SUBDIRECTOR A", config) is False


def test_resolver_inclusion_director_general_cubre_variantes():
    config = {"puestos": [{"puesto": "DIRECTOR GENERAL", "incluir": True}]}
    assert resolver_inclusion("DIRECTOR GENERAL", config) is True
    assert resolver_inclusion("DIRECTOR GENERAL A", config) is True
    assert resolver_inclusion("DIRECTOR GENERAL B", config) is True


def test_filtrar_por_config_excluye_familia():
    config = {
        "puestos": [
            {"puesto": "DIRECTOR DE ÁREA", "incluir": True},
            {"puesto": "SUBDIRECTOR", "incluir": False},
        ]
    }
    df = pd.DataFrame({
        "puesto_canonico": ["DIRECTOR DE ÁREA A", "SUBDIRECTOR A"],
        "categoria": [13118, 13120],
    })
    filtrado = filtrar_por_config(df, config)
    assert len(filtrado) == 1
    assert filtrado.iloc[0]["puesto_canonico"] == "DIRECTOR DE ÁREA A"


def test_agrupar_por_unidad_conserva_menor_categoria(df_estructura_mini):
    agrupado = agrupar_por_unidad(df_estructura_mini)
    centro_a = agrupado[agrupado["centro"] == "CENTRO A"]
    assert len(centro_a) == 1
    assert centro_a.iloc[0]["categoria"] == 13118
    assert centro_a.iloc[0]["nombres"] == "JUAN"
