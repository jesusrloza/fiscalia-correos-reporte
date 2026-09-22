"""Tests de la referencia RRHH (join por CURP) y adapter v2."""
import pandas as pd

from config import EXCLUSIONES_PUESTO, PATRONES_TRIADA
from src.fge_reporte.core.personal_activo_adapter import normalizar_personal_activo
from src.fge_reporte.core.referencia_rrhh import unir_referencia_personal
from src.fge_reporte.triada.classifier import clasificar_triada


def test_adapter_esatus_y_localidad():
    df = pd.DataFrame({
        "NO.": [1],
        "ADSCRIPCIÓN": ["FISCALÍA REGIONAL"],
        "LOCALIDAD": ["MORELIA"],
        "PATERNO": ["PEREZ"],
        "MATERNO": ["LOPEZ"],
        "NOMBRES": ["JUAN"],
        "CURP": ["PELJ800101HDFRRN09"],
        "PUESTO": ["PERITO A"],
        "ESATUS": ["ACTIVO"],
    })
    out = normalizar_personal_activo(df)
    assert "Estatus" in out.columns
    assert str(out.iloc[0]["Estatus"]).upper() == "ACTIVO"
    assert out.iloc[0]["Región"] == "MORELIA"
    assert "Área" in out.columns
    activos = out[out["Estatus"].astype(str).str.strip().str.lower() == "activo"]
    assert len(activos) == 1


def test_join_referencia_no_pisa_puesto():
    pa = pd.DataFrame({
        "CURP": ["RIGF800101HDFVMR08"],
        "Puesto": ["SUBDIRECTOR A"],
        "Área": ["DIRECCIÓN GENERAL DE TECNOLOGÍAS DE LA INFORMACIÓN, PLANEACIÓN Y ESTADÍSTICA"],
        "Estatus": ["ACTIVO"],
        "Nombre": ["FERNANDO RIVERA GARCIA"],
    })
    ref = pd.DataFrame({
        "CURP": ["RIGF800101HDFVMR08"],
        "ruta_referencia": ["DGTIPE -> Subdirección de Inovación -229"],
        "telefono_referencia": ["4430000000"],
        "es_titular_referencia": ["No"],
        "puesto_en_referencia": ['PERITO "A"'],
        "centro_referencia": ["SUBDIRECTOR(A) DE LICITACION"],
        "categoria_referencia": ["13120"],
    })
    out = unir_referencia_personal(pa, ref)
    assert out.iloc[0]["Puesto"] == "SUBDIRECTOR A"
    assert out.iloc[0]["ruta_referencia"].endswith("-229")
    assert out.iloc[0]["puesto_en_referencia"] == 'PERITO "A"'


def test_subdirector_no_entra_a_triada():
    assert clasificar_triada("SUBDIRECTOR A", PATRONES_TRIADA, EXCLUSIONES_PUESTO) is None
    assert clasificar_triada('PERITO "A"', PATRONES_TRIADA, EXCLUSIONES_PUESTO) == "Perito"
    assert clasificar_triada("PERITO A", PATRONES_TRIADA, EXCLUSIONES_PUESTO) == "Perito"


def test_construir_referencia_une_ua_y_estructura(tmp_path):
    from src.fge_reporte.core.referencia_rrhh import construir_referencia, cargar_referencia

    rrhh = tmp_path / "rrhh"
    rrhh.mkdir()
    ua = pd.DataFrame({
        "Nombre": ["ANA EJEMPLO"],
        "CURP": ["XAXX010101HDFXXX09"],
        "Puesto": ['PERITO "A"'],
        "Área": ["Fiscalía Regional -> Unidad - 101"],
        "telefono": ["4431111111"],
        "Es titular": ["No"],
    })
    ua.to_excel(rrhh / "UsuariosActivos RH.xlsx", index=False)
    est = pd.DataFrame({
        "CATEGORIA": [13120],
        "PATERNO": ["EJEMPLO"],
        "MATERNO": ["UNO"],
        "NOMBRES": ["ANA"],
        "ADSCRIPCION": ["FISCALÍA REGIONAL"],
        "CENTRO": ["UNIDAD DE INVESTIGACION"],
        "LOCALIDAD": ["MORELIA"],
        "PUESTO": ["SUBDIRECTOR A"],
        "CURP": ["XAXX010101HDFXXX09"],
    })
    est.to_excel(rrhh / "ESTRUCTURA.xlsx", index=False)

    destino = construir_referencia(inputs_dir=tmp_path)
    ref = cargar_referencia(destino)
    row = ref.set_index("CURP").loc["XAXX010101HDFXXX09"]
    assert "Unidad - 101" in str(row["ruta_referencia"])
    assert row["centro_referencia"] == "UNIDAD DE INVESTIGACION"
    assert str(row["categoria_referencia"]) == "13120"
    assert row["puesto_en_referencia"] == 'PERITO "A"'
