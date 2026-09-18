"""Tests del inventario 1:1 de cuentas Google Workspace."""
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import load_workbook

from config import INPUTS_DIR
from src.fge_reporte.common.gw_loader import preparar_nombres_user_download
from src.fge_reporte.common.text import normalizar_nombre
from src.fge_reporte.core.config_loader import cargar_config
from src.fge_reporte.inventario.analyzer import construir_inventario
from src.fge_reporte.inventario.excel_reporter import generar_excel_inventario
from src.fge_reporte.inventario.multiples import agrupar_multiples_correos
from src.fge_reporte.organigrama.email_classifier import clasificar_display_name
from src.fge_reporte.reports.handlers import HANDLERS

DOMINIO = "fiscaliamichoacan.gob.mx"


def _email(local: str) -> str:
    return f"{local}@{DOMINIO}"


def _gw_row(local: str, first: str, last: str, **extra) -> dict:
    first = first or ""
    last = last or ""
    return {
        "email": _email(local),
        "first_name": first,
        "last_name": last,
        "local_part": local,
        "nombre_completo_gw": f"{first} {last}".strip(),
        "nombre_norm_gw": normalizar_nombre(f"{first} {last}"),
        "creation_time": extra.get("creation_time", "2020/01/15 08:00:00"),
        "last_sign_in": extra.get("last_sign_in", "2026/09/01 10:00:00"),
        "gw_status": extra.get("gw_status", "Active"),
        "org_unit_path": extra.get("org_unit_path", "/FGE"),
        "department": extra.get("department", ""),
        "curp": extra.get("curp"),
    }


def _unidad(**kwargs) -> dict:
    base = {
        "id_renglon": 0,
        "id_organigrama": "03.05",
        "unidad_responsable": "Instituto de Capacitacion y Servicio Profesional de Carrera",
        "unidad_ejecutora": "Direccion Academica",
        "unidad_informante": None,
        "unidad_final": None,
        "unidad_efectiva": "Direccion Academica",
        "nivel": "UE",
        "nivel_renglon": "UE",
        "nombre": None,
        "apellido_paterno": None,
        "apellido_materno": None,
        "correos_raw": f"{_email('academica')}, {_email('cbarrera')}",
    }
    base.update(kwargs)
    return base


def _df_casos() -> tuple[pd.DataFrame, pd.DataFrame]:
    df_gw = pd.DataFrame([
        _gw_row("academica", "Direccion", "Academica"),
        _gw_row("cbarrera", "Carmen Lucia", "Barrera Soto"),
        _gw_row("carpetas.zamora", "Carpetas de Investigacion", "Zamora"),
        _gw_row("zamora", "Fiscalía Regional", "Zamora"),
        _gw_row("mzamora", "María", "Zamora"),
        _gw_row("fiscalia.zamora", "María", "Zamora"),
        _gw_row("juan.perez", "Juan", "Pérez"),
        _gw_row("jmontes.victimas", "Jorge", "Montes"),
        _gw_row("extra.suspendido", "Pedro", "Lopez", gw_status="Suspended"),
        _gw_row("a.navarro.mp", "Alejandra", "Navarro Ruiz"),
        _gw_row("rfuentes.policia.uecs", "Raul Andres", "Fuentes Medina"),
        _gw_row("amedina.periciales", "Ana Gabriela", "Medina Lara"),
        _gw_row("lmontoya.mp.morelia", "Diana", "De La Luz Montoya"),
        _gw_row("esandoval.dpc.inteligencia", "Ernesto Ivan", "Sandoval Herrera"),
        _gw_row("mario.delao.r", "Mario Ernesto", "De La O Ruiz"),
        _gw_row("adquisiciones", "Adquisiciones", "FGE"),
        _gw_row("denunciasenlinea", "Denuncia", "en Línea"),
        _gw_row("denunciaenlinea", "Denuncia", "en Línea"),
        _gw_row("cloud-sec-av", "Cloud-Sec-AV", "Service Admin"),
        _gw_row("cjimmorelia", "Centro de Justicia Integral para las Mujeres", "FGE"),
        _gw_row("criminalistica.sp", "Hugo Alberto", "Rangel Ortiz"),
        _gw_row("homicidios", "Andrés", "Ochoa Castro"),
    ])
    df_unidades = pd.DataFrame([
        _unidad(),
        _unidad(
            id_renglon=1,
            id_organigrama="01.02",
            unidad_responsable="Fiscalia Regional Zamora",
            unidad_ejecutora="Carpetas de Investigacion",
            unidad_efectiva="Carpetas de Investigacion",
            correos_raw=f"{_email('carpetas.zamora')}, {_email('zamora')}",
        ),
        _unidad(
            id_renglon=2,
            id_organigrama="09.01",
            unidad_responsable="Unidad de Prueba",
            unidad_ejecutora="Litigacion",
            unidad_efectiva="Litigacion",
            correos_raw=_email("juan.perez"),
        ),
        _unidad(
            id_renglon=3,
            id_organigrama="04.01",
            unidad_responsable="Centro de Justicia Integral para las Mujeres",
            unidad_ejecutora="CJIM Morelia",
            unidad_efectiva="CJIM Morelia",
            correos_raw=_email("cjimmorelia"),
        ),
        _unidad(
            id_renglon=4,
            id_organigrama="05.01",
            unidad_responsable="Servicios Periciales",
            unidad_ejecutora="Criminalistica",
            unidad_efectiva="Criminalistica",
            correos_raw=_email("criminalistica.sp"),
        ),
        _unidad(
            id_renglon=5,
            id_organigrama="06.01",
            unidad_responsable="Vicefiscalia de Delitos de Alto Impacto",
            unidad_ejecutora="Homicidios",
            unidad_efectiva="Homicidios",
            correos_raw=_email("homicidios"),
        ),
    ])
    return df_gw, df_unidades


def _user_download_disponible() -> bool:
    gw = INPUTS_DIR / "google_workspace"
    org = INPUTS_DIR / "organigrama"
    if not gw.is_dir() or not org.is_dir():
        return False
    tiene_gw = any(
        f.is_file() and not f.name.startswith("~$")
        and f.suffix.lower() in (".xlsx", ".xls", ".csv")
        for f in gw.iterdir()
    )
    tiene_org = any(
        f.is_file() and "consolidado" in f.name.lower()
        for f in org.iterdir()
    )
    return tiene_gw and tiene_org


def test_preparar_nombres_mapea_creation_time_sin_perder_filas():
    bruto = pd.DataFrame({
        "First Name [Required]": ["Ana", "Luis"],
        "Last Name [Required]": ["Perez", "Garcia"],
        "Email Address [Required]": [_email("aperez"), _email("lgarcia")],
        "Last Sign In [READ ONLY]": ["2026/01/01 00:00:00", "Never logged in"],
        "Creation Time [READ ONLY]": ["2019/03/01 12:00:00", "2021/06/02 09:00:00"],
        "Status [READ ONLY]": ["Active", "Suspended"],
    })
    n = len(bruto)
    out = preparar_nombres_user_download(bruto)
    assert len(out) == n
    assert list(out["creation_time"]) == ["2019/03/01 12:00:00", "2021/06/02 09:00:00"]
    assert "Suspended" in set(out["gw_status"])


def test_inventario_conserva_universo_uno_a_uno():
    df_gw, df_org = _df_casos()
    out = construir_inventario(df_gw, df_org)
    assert len(out) == len(df_gw)
    assert list(out["email"]) == list(df_gw["email"])


def test_cbarrera_nominal_academica_area_ambos_en_v5():
    df_gw, df_org = _df_casos()
    out = construir_inventario(df_gw, df_org).set_index("email")
    academica = out.loc[_email("academica")]
    cbarrera = out.loc[_email("cbarrera")]
    assert academica["clasificacion"] == "area"
    assert cbarrera["clasificacion"] == "nominal"
    assert bool(academica["en_catalogo_v5"]) is True
    assert bool(cbarrera["en_catalogo_v5"]) is True
    assert bool(academica["nominal_en_catalogo_v5"]) is False
    assert bool(cbarrera["nominal_en_catalogo_v5"]) is True


def test_zamora_geografico_y_nominal():
    df_gw, df_org = _df_casos()
    out = construir_inventario(df_gw, df_org).set_index("email")
    assert out.loc[_email("carpetas.zamora"), "clasificacion"] == "area"
    assert out.loc[_email("zamora"), "clasificacion"] == "area"
    assert out.loc[_email("mzamora"), "clasificacion"] == "nominal"


def test_casos_display_name_a_d():
    df_gw, df_org = _df_casos()
    out = construir_inventario(df_gw, df_org).set_index("email")

    caso_a = out.loc[_email("fiscalia.zamora")]
    assert caso_a["clasificacion"] == "area"
    assert caso_a["tipo_nombre_gw"] == "persona"
    assert bool(caso_a["area_con_nombre_persona"]) is True

    caso_b = out.loc[_email("juan.perez")]
    assert caso_b["clasificacion"] == "nominal"
    assert bool(caso_b["area_con_nombre_persona"]) is False
    assert bool(caso_b["nominal_en_catalogo_v5"]) is True

    caso_c = out.loc[_email("zamora")]
    assert caso_c["clasificacion"] == "area"
    assert caso_c["tipo_nombre_gw"] == "area"
    assert bool(caso_c["area_con_nombre_persona"]) is False

    caso_d = out.loc[_email("jmontes.victimas")]
    assert caso_d["clasificacion"] == "nominal"
    assert bool(caso_d["area_con_nombre_persona"]) is False


def test_falsos_positivos_area_nombre_persona():
    df_gw, df_org = _df_casos()
    out = construir_inventario(df_gw, df_org).set_index("email")

    for local in (
        "a.navarro.mp",
        "rfuentes.policia.uecs",
        "amedina.periciales",
        "lmontoya.mp.morelia",
        "esandoval.dpc.inteligencia",
        "mario.delao.r",
    ):
        fila = out.loc[_email(local)]
        assert fila["clasificacion"] == "nominal", local
        assert bool(fila["area_con_nombre_persona"]) is False, local

    for local in ("adquisiciones", "denunciasenlinea", "denunciaenlinea", "cloud-sec-av"):
        fila = out.loc[_email(local)]
        assert fila["clasificacion"] == "area", local
        assert fila["tipo_nombre_gw"] == "area", local
        assert bool(fila["area_con_nombre_persona"]) is False, local


def test_unidades_en_v5_no_salen_como_nominal_en_catalogo():
    df_gw, df_org = _df_casos()
    out = construir_inventario(df_gw, df_org).set_index("email")

    for local in ("cjimmorelia", "criminalistica.sp"):
        fila = out.loc[_email(local)]
        assert fila["clasificacion"] == "area", local
        assert bool(fila["en_catalogo_v5"]) is True, local
        assert bool(fila["nominal_en_catalogo_v5"]) is False, local

    homicidios = out.loc[_email("homicidios")]
    assert homicidios["clasificacion"] == "area"
    assert homicidios["tipo_nombre_gw"] == "persona"
    assert bool(homicidios["area_con_nombre_persona"]) is True
    assert bool(homicidios["nominal_en_catalogo_v5"]) is False


def test_clasificar_display_name_maria_vs_fiscalia():
    tokens = {"fiscaliaregionalzamora", "zamora"}
    assert clasificar_display_name("María", "Zamora", tokens) == "persona"
    assert clasificar_display_name("Fiscalía Regional", "Zamora", tokens) == "area"


def test_sin_rrhh_no_falla_y_puesto_vacio():
    df_gw, df_org = _df_casos()
    out = construir_inventario(df_gw, df_org, df_rrhh=None, df_estructura=None)
    assert out["puesto"].isna().all()
    assert set(out["metodo_cruce_rrhh"].unique()) == {"sin_cruce"}
    assert not out["es_titular_estructura"].astype(bool).any()


def test_cruce_rrhh_exacto_no_usa_fuzzy():
    df_gw, df_org = _df_casos()
    df_rrhh = pd.DataFrame([
        {
            "Nombre": "CARMEN LUCIA BARRERA SOTO",
            "nombre": "CARMEN LUCIA",
            "paterno": "BARRERA",
            "materno": "SOTO",
            "puesto": "DIRECTORA ACADEMICA",
            "adscripcion": "Direccion Academica",
            "categoria": "A",
            "CURP": "BASC801215MDFRTR06",
        },
        {
            "Nombre": "MARIA ZAMORA GARCIA",
            "nombre": "MARIA",
            "paterno": "ZAMORA",
            "materno": "GARCIA",
            "puesto": "AUXILIAR ADMINISTRATIVO",
            "adscripcion": "Fiscalia Regional Zamora",
            "CURP": "ZAGM850101MDFMRR08",
        },
    ])
    df_est = pd.DataFrame([
        {
            "nombres": "Carmen Lucia",
            "paterno": "Barrera",
            "materno": "Soto",
            "puesto": "DIRECTOR DE AREA A",
            "adscripcion": "Direccion Academica",
            "curp": "BASC801215MDFRTR06",
            "vacante": False,
        }
    ])
    out = construir_inventario(df_gw, df_org, df_rrhh, df_est).set_index("email")
    cbarrera = out.loc[_email("cbarrera")]
    assert cbarrera["puesto"] == "DIRECTORA ACADEMICA"
    assert cbarrera["adscripcion"] == "Direccion Academica"
    assert cbarrera["metodo_cruce_rrhh"] == "nombre_exacto"
    assert bool(cbarrera["es_titular_estructura"]) is True
    assert cbarrera["puesto_estructura"] == "DIRECTOR DE AREA A"
    assert "fuzzy" not in set(out["metodo_cruce_rrhh"])

    mzamora = out.loc[_email("mzamora")]
    assert mzamora["metodo_cruce_rrhh"] == "sin_cruce"
    assert pd.isna(mzamora["puesto"])


def test_cruce_por_curp_exacto():
    df_gw, df_org = _df_casos()
    df_gw = df_gw.copy()
    df_gw.loc[df_gw["local_part"] == "cbarrera", "curp"] = "BASC801215MDFRTR06"
    df_rrhh = pd.DataFrame([{
        "Nombre": "OTRO NOMBRE QUE NO COINCIDE",
        "puesto": "PROFESIONAL ESPECIALIZADO",
        "adscripcion": "Direccion Academica",
        "CURP": "BASC801215MDFRTR06",
    }])
    out = construir_inventario(df_gw, df_org, df_rrhh).set_index("email")
    assert out.loc[_email("cbarrera"), "metodo_cruce_rrhh"] == "curp_exacto"
    assert out.loc[_email("cbarrera"), "puesto"] == "PROFESIONAL ESPECIALIZADO"


def test_excel_inventario_hojas_y_conteo(tmp_path):
    df_gw, df_org = _df_casos()
    df = construir_inventario(df_gw, df_org)
    ruta = Path(tmp_path) / "inventario_correos.xlsx"
    generar_excel_inventario(df, ruta)
    wb = load_workbook(ruta)
    assert wb.sheetnames == [
        "Inventario", "AreaNombrePersona", "Dudosos", "NominalEnCatalogoV5",
        "PersonaVariosCorreos", "Resumen",
    ]
    ws = wb["Inventario"]
    n_filas = ws.max_row - 1
    assert n_filas == len(df_gw)
    assert wb["AreaNombrePersona"].max_row - 1 == int(df["area_con_nombre_persona"].sum())
    assert wb["PersonaVariosCorreos"].max_row >= 2


def _df_zoe() -> tuple[pd.DataFrame, pd.DataFrame]:
    df_gw = pd.DataFrame([
        _gw_row("zcordero.ic", "Zoe", "Cordero Alvarado"),
        _gw_row("director.ic", "Zoe", "Cordero Alvarado"),
        _gw_row("institutodecapacitacion", "Zoe", "Cordero Alvarado"),
        _gw_row("instituto", "Instituto de Capacitacion", "FGE"),
    ])
    df_org = pd.DataFrame([
        _unidad(
            id_renglon=0,
            id_organigrama="03",
            unidad_responsable="Instituto de Capacitacion y Servicio Profesional de Carrera",
            unidad_ejecutora=None,
            unidad_efectiva="Instituto de Capacitacion y Servicio Profesional de Carrera",
            nivel="UR",
            nivel_renglon="UR",
            nombre="Zoe",
            apellido_paterno="Cordero",
            apellido_materno="Alvarado",
            correos_raw=f"{_email('instituto')}, {_email('institutodecapacitacion')}",
        ),
    ])
    return df_gw, df_org


def test_zoe_cuatro_correos_nombre_gw_y_titular_v5():
    df_gw, df_org = _df_zoe()
    inv = construir_inventario(df_gw, df_org)
    multi = agrupar_multiples_correos(inv, df_org)
    correos = set(multi["email"])
    assert correos == {
        _email("zcordero.ic"),
        _email("director.ic"),
        _email("institutodecapacitacion"),
        _email("instituto"),
    }
    assert (multi["cantidad"] == 4).all()
    assert not multi["nombre_incompleto"].any()
    instituto = multi[multi["email"] == _email("instituto")].iloc[0]
    assert instituto["origen_vinculo"] == "v5_titular"
    assert bool(instituto["en_gw"]) is True
    assert "v5_titular" in multi.loc[
        multi["email"] == _email("institutodecapacitacion"), "origen_vinculo"
    ].iloc[0]
    assert "gw_nombre" in multi.loc[
        multi["email"] == _email("zcordero.ic"), "origen_vinculo"
    ].iloc[0]


def test_maria_zamora_cluster_nombre_incompleto_no_partir():
    df_gw, df_org = _df_casos()
    inv = construir_inventario(df_gw, df_org)
    multi = agrupar_multiples_correos(inv, df_org)
    maria = multi[multi["email"].isin({_email("mzamora"), _email("fiscalia.zamora")})]
    assert set(maria["email"]) == {_email("mzamora"), _email("fiscalia.zamora")}
    assert maria["nombre_incompleto"].all()
    assert not maria["posible_homonimo"].any()
    assert maria["persona"].nunique() == 1


def test_display_area_compartido_no_es_persona():
    df_gw, df_org = _df_casos()
    inv = construir_inventario(df_gw, df_org)
    multi = agrupar_multiples_correos(inv, df_org)
    correos = set(multi["email"])
    assert _email("denunciaenlinea") not in correos
    assert _email("denunciasenlinea") not in correos


def test_correo_solo_en_v5_flag_ausente_gw():
    df_gw = pd.DataFrame([
        _gw_row("zcordero.ic", "Zoe", "Cordero Alvarado"),
    ])
    df_org = pd.DataFrame([
        _unidad(
            nombre="Zoe",
            apellido_paterno="Cordero",
            apellido_materno="Alvarado",
            unidad_responsable="Instituto de Capacitacion",
            unidad_efectiva="Instituto de Capacitacion",
            correos_raw=f"{_email('zcordero.ic')}, {_email('instituto')}",
        ),
    ])
    inv = construir_inventario(df_gw, df_org)
    multi = agrupar_multiples_correos(inv, df_org)
    solo_v5 = multi[multi["email"] == _email("instituto")].iloc[0]
    assert bool(solo_v5["ausente_gw"]) is True
    assert bool(solo_v5["en_gw"]) is False
    assert solo_v5["origen_vinculo"] == "v5_titular"
    assert bool(multi[multi["email"] == _email("zcordero.ic")].iloc[0]["ausente_gw"]) is False


def test_suspendido_cuenta_para_umbral():
    df_gw = pd.DataFrame([
        _gw_row("plopez", "Pedro", "Lopez Garcia"),
        _gw_row("plopez.ic", "Pedro", "Lopez Garcia", gw_status="Suspended"),
    ])
    df_org = pd.DataFrame([_unidad(correos_raw="")])
    inv = construir_inventario(df_gw, df_org)
    multi = agrupar_multiples_correos(inv, df_org)
    assert set(multi["email"]) == {_email("plopez"), _email("plopez.ic")}
    assert "Suspended" in set(multi["gw_status"])


def test_titular_varios_renglones_v5():
    df_gw = pd.DataFrame([
        _gw_row("zcordero.ic", "Zoe", "Cordero Alvarado"),
    ])
    df_org = pd.DataFrame([
        _unidad(
            id_renglon=0,
            id_organigrama="03",
            nombre="Zoe",
            apellido_paterno="Cordero",
            apellido_materno="Alvarado",
            unidad_responsable="Instituto de Capacitacion",
            unidad_efectiva="Instituto de Capacitacion",
            correos_raw=_email("instituto"),
        ),
        _unidad(
            id_renglon=1,
            id_organigrama="03.01",
            nombre="Zoe",
            apellido_paterno="Cordero",
            apellido_materno="Alvarado",
            unidad_responsable="Instituto de Capacitacion",
            unidad_ejecutora="Direccion Academica",
            unidad_efectiva="Direccion Academica",
            correos_raw=_email("academica.ic"),
        ),
    ])
    inv = construir_inventario(df_gw, df_org)
    multi = agrupar_multiples_correos(inv, df_org)
    assert set(multi["email"]) == {
        _email("zcordero.ic"),
        _email("instituto"),
        _email("academica.ic"),
    }
    assert multi["titular_varios_renglones_v5"].all()


def test_handler_y_config_registrados():
    config = cargar_config()
    reporte = config.reporte_por_id("inventario_gw")
    assert reporte is not None
    assert reporte.enabled is True
    assert reporte.requires == ["google_workspace", "organigrama"]
    assert "PersonaVariosCorreos" in reporte.outputs[0].hojas
    assert "inventario_gw" in HANDLERS


@pytest.mark.skipif(not _user_download_disponible(), reason="requiere insumos GW y organigrama en inputs/")
def test_conteo_coincide_con_user_download_real():
    from src.fge_reporte.common.gw_loader import cargar_user_download
    from src.fge_reporte.organigrama.loader import cargar_organigrama

    df_gw = preparar_nombres_user_download(cargar_user_download(INPUTS_DIR, None))
    df_org = cargar_organigrama(INPUTS_DIR, None)
    out = construir_inventario(df_gw, df_org)
    assert len(out) == len(df_gw)
