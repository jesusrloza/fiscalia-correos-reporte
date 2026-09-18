"""Cruce triada: identidad, solo nominales y OR de acceso."""
from datetime import datetime

import pandas as pd

from src.fge_reporte.common.funnel import analizar_embudo
from src.fge_reporte.common.text import normalizar_nombre
from src.fge_reporte.triada.matcher import filtrar_nominales_gw, realizar_matching

DOMINIO = "fiscaliamichoacan.gob.mx"
PERIODOS = [
    ("Última semana", 7),
    ("Último mes", 30),
    ("Últimos 6 meses", 180),
    ("Último año", 365),
    ("Más de un año", None),
]
FECHA_REF = datetime(2026, 9, 18, 12, 0, 0)
CURP_OK = "GARC800101HDFRRN09"


def _email(local: str) -> str:
    return f"{local}@{DOMINIO}"


def _gw_row(local: str, first: str, last: str, **extra) -> dict:
    return {
        "email": _email(local),
        "first_name": first,
        "last_name": last,
        "local_part": local,
        "nombre_completo_gw": f"{first} {last}".strip(),
        "nombre_norm_gw": normalizar_nombre(f"{first} {last}"),
        "last_sign_in": extra.get("last_sign_in", "2026/09/01 10:00:00"),
        "gw_status": extra.get("gw_status", "Active"),
        "curp": extra.get("curp"),
    }


def _rh(**kwargs) -> pd.DataFrame:
    base = {
        "Nombre": "Juan Perez",
        "CURP": None,
        "Puesto": "AGENTE DEL MINISTERIO PUBLICO",
        "tipo_triada": "MP",
    }
    base.update(kwargs)
    return pd.DataFrame([base])


def test_curp_gana_a_nombre_exacto_enganoso():
    df_rh = _rh(Nombre="Juan Perez", CURP=CURP_OK)
    df_gw = pd.DataFrame([
        _gw_row("juan.perez", "Juan", "Perez", last_sign_in="Never Logged In"),
        _gw_row("pedro.ramirez", "Pedro", "Ramirez", curp=CURP_OK, last_sign_in="2026/08/01 09:00:00"),
    ])
    out = realizar_matching(df_rh, df_gw)
    row = out.iloc[0]
    assert row["metodo_cruce"] == "curp_exacto"
    assert row["email"] == _email("pedro.ramirez")
    assert row["match_tipo"] == "seguro"


def test_cuenta_de_area_con_nombre_persona_no_cuenta():
    df_rh = _rh(Nombre="Beatriz Ortega Castro")
    df_gw = pd.DataFrame([
        _gw_row("carpetas.zamora", "Beatriz", "Ortega Castro"),
    ])
    nominales = filtrar_nominales_gw(df_gw)
    assert nominales.empty
    out = realizar_matching(df_rh, nominales)
    row = out.iloc[0]
    assert row["match_tipo"] == "sin_match"
    assert pd.isna(row["email"]) or not row["email"]


def test_dos_nominales_or_de_acceso():
    df_rh = _rh(Nombre="Beatriz Ortega Castro")
    df_gw = pd.DataFrame([
        _gw_row("beatriz.ortega", "Beatriz", "Ortega Castro", last_sign_in="Never Logged In"),
        _gw_row("beatriz.ortega.c", "Beatriz", "Ortega Castro", last_sign_in="2026/03/15 08:00:00"),
    ])
    nominales = filtrar_nominales_gw(df_gw)
    assert set(nominales["email"]) == {_email("beatriz.ortega"), _email("beatriz.ortega.c")}
    out = realizar_matching(df_rh, nominales)
    row = out.iloc[0]
    assert row["metodo_cruce"] == "nombre_exacto"
    assert row["match_tipo"] == "seguro"
    assert set(row["emails"]) == {_email("beatriz.ortega"), _email("beatriz.ortega.c")}
    assert row["email"] == _email("beatriz.ortega.c")
    out = analizar_embudo(out, FECHA_REF, PERIODOS)
    assert bool(out.iloc[0]["tiene_correo"]) is True
    assert bool(out.iloc[0]["ha_accedido"]) is True


def test_fuzzy_dudoso_no_cuenta_como_creado():
    df_rh = _rh(Nombre="Carlos Duran Ruiz")
    df_gw = pd.DataFrame([
        _gw_row("carlos.duran", "Carlos", "Duran Rivas"),
    ])
    out = realizar_matching(df_rh, df_gw, umbral_match=99, umbral_dudoso=70, umbral_apellido=50)
    row = out.iloc[0]
    assert row["match_tipo"] == "dudoso"
    assert row["metodo_cruce"] == "fuzzy"
    assert row["email"] is None
    out = analizar_embudo(out, FECHA_REF, PERIODOS)
    assert bool(out.iloc[0]["tiene_correo"]) is False


def test_suspendida_con_acceso_viejo_cuenta_con_acceso():
    df_rh = _rh(Nombre="Pedro Lopez Garcia")
    df_gw = pd.DataFrame([
        _gw_row(
            "plopez",
            "Pedro",
            "Lopez Garcia",
            gw_status="Suspended",
            last_sign_in="2020/01/15 10:00:00",
        ),
    ])
    out = realizar_matching(df_rh, filtrar_nominales_gw(df_gw))
    row = out.iloc[0]
    assert row["match_tipo"] == "seguro"
    assert row["email"] == _email("plopez")
    out = analizar_embudo(out, FECHA_REF, PERIODOS)
    assert bool(out.iloc[0]["tiene_correo"]) is True
    assert bool(out.iloc[0]["ha_accedido"]) is True
    assert out.iloc[0]["periodo_acceso"] == "Más de un año"
