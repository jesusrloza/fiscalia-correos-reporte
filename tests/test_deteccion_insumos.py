"""Tests de detección de insumos (RRHH, GW, organigrama v5)."""
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import Workbook

from config import RRHH_HEADER_ROW, RRHH_PERSONAL_FILE, RRHH_PERSONAL_FILE_LEGACY

_ENCABEZADOS_V5 = [
    "ID", "Unidad Responsable", "Unidad Ejecutora", "Unidad Informante", "Unidad Final",
    "Región", "Nombre(s)", "Ap. Paterno", "Ap. Materno", "Nivel Renglón",
    "Correos Verificados en Google", "Propuestas", "Origen",
]


def _escribir_rrhh_personal_pa(ruta: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.append([
        "NO.", "ADSCRIPCIÓN", "LOCALIDAD", "PATERNO", "MATERNO",
        "NOMBRES", "CURP", "PUESTO", "ESATUS", "FECHA INGRESO",
    ])
    ws.append([
        1, "FISCALÍA REGIONAL", "MORELIA", "PEREZ", "LOPEZ",
        "JUAN", "PELJ800101HDFRRN09", "PERITO A", "ACTIVO", "2015-01-01",
    ])
    wb.save(ruta)


def _escribir_rrhh_personal_ua(ruta: Path) -> None:
    wb = Workbook()
    ws = wb.active
    for _ in range(RRHH_HEADER_ROW):
        ws.append(["meta"])
    ws.append(["Nombre", "CURP", "Puesto", "Estatus", "Área"])
    ws.append(["JUAN PEREZ LOPEZ", "PELJ800101HDFRRN09", 'PERITO "A"', "Activo", "Servicios Periciales -> Unidad - 1"])
    wb.save(ruta)


def _escribir_organigrama_v5(ruta: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.append(_ENCABEZADOS_V5)
    ws.append([
        "01", "UR-1", None, None, None, "Morelia",
        "Ana", "Perez", "Lopez", "UR",
        "area@fiscaliamichoacan.gob.mx", None, "V5",
    ])
    wb.save(ruta)


def _escribir_user_download(ruta: Path) -> None:
    pd.DataFrame(
        {
            "First Name [Required]": ["Juan"],
            "Last Name [Required]": ["Perez"],
            "Email Address [Required]": ["juan@fiscaliamichoacan.gob.mx"],
            "Last Sign In [READ ONLY]": ["2026/01/01 00:00:00"],
        }
    ).to_csv(ruta, index=False)


def _layout_insumos(base: Path, *, con_rrhh: bool = True, con_ua: bool = False) -> Path:
    rrhh_dir = base / "rrhh"
    org_dir = base / "organigrama"
    gw_dir = base / "google_workspace"
    rrhh_dir.mkdir(parents=True)
    org_dir.mkdir(parents=True)
    gw_dir.mkdir(parents=True)

    _escribir_organigrama_v5(org_dir / "FGE_Correos_Organigrama_Consolidado_v5.xlsx")
    _escribir_user_download(gw_dir / "User_Download_test.csv")
    if con_rrhh:
        _escribir_rrhh_personal_pa(rrhh_dir / RRHH_PERSONAL_FILE)
    if con_ua:
        _escribir_rrhh_personal_ua(rrhh_dir / RRHH_PERSONAL_FILE_LEGACY)
    return base


def _patch_rrhh(monkeypatch, inputs: Path) -> None:
    import config
    from src.fge_reporte.common import gw_loader

    monkeypatch.setattr(config, "INPUTS_DIR", inputs)
    monkeypatch.setattr(config, "INPUTS_RRHH_DIR", inputs / "rrhh")
    monkeypatch.setattr(config, "INPUTS_ORGANIGRAMA_DIR", inputs / "organigrama")
    monkeypatch.setattr(config, "INPUTS_GW_DIR", inputs / "google_workspace")
    monkeypatch.setattr(gw_loader, "INPUTS_DIR", inputs)
    monkeypatch.setattr(gw_loader, "INPUTS_RRHH_DIR", inputs / "rrhh")
    monkeypatch.setattr(gw_loader, "INPUTS_ORGANIGRAMA_DIR", inputs / "organigrama")
    monkeypatch.setattr(gw_loader, "INPUTS_GW_DIR", inputs / "google_workspace")


class TestDeteccionRRHH:
    def test_elige_personal_activo(self, tmp_path, monkeypatch):
        from src.fge_reporte.common import gw_loader

        inputs = _layout_insumos(tmp_path)
        _patch_rrhh(monkeypatch, inputs)
        ruta = gw_loader.detectar_archivo_rrhh_personal(inputs)
        assert ruta.name == RRHH_PERSONAL_FILE

    def test_pa_gana_aunque_exista_ua(self, tmp_path, monkeypatch):
        from src.fge_reporte.common import gw_loader

        inputs = _layout_insumos(tmp_path, con_ua=True)
        _patch_rrhh(monkeypatch, inputs)
        ruta = gw_loader.detectar_archivo_rrhh_personal(inputs)
        assert ruta.name == RRHH_PERSONAL_FILE

    def test_fallback_solo_ua_en_raiz(self, tmp_path, monkeypatch):
        from src.fge_reporte.common import gw_loader

        inputs = _layout_insumos(tmp_path, con_rrhh=False, con_ua=True)
        _patch_rrhh(monkeypatch, inputs)
        ruta = gw_loader.detectar_archivo_rrhh_personal(inputs)
        assert ruta.name == RRHH_PERSONAL_FILE_LEGACY

    def test_ua_en_archivo_no_se_elige(self, tmp_path, monkeypatch):
        from src.fge_reporte.common import gw_loader

        inputs = _layout_insumos(tmp_path, con_rrhh=False)
        archivo = inputs / "rrhh" / "archivo"
        archivo.mkdir()
        _escribir_rrhh_personal_ua(archivo / RRHH_PERSONAL_FILE_LEGACY)
        _patch_rrhh(monkeypatch, inputs)
        with pytest.raises(FileNotFoundError, match=RRHH_PERSONAL_FILE):
            gw_loader.detectar_archivo_rrhh_personal(inputs)

    def test_sin_personal_no_usa_organigrama(self, tmp_path, monkeypatch):
        from src.fge_reporte.common import gw_loader

        inputs = _layout_insumos(tmp_path, con_rrhh=False)
        _patch_rrhh(monkeypatch, inputs)
        with pytest.raises(FileNotFoundError, match=RRHH_PERSONAL_FILE):
            gw_loader.detectar_archivo_rrhh_personal(inputs)

    def test_estructura_en_archivo_no_se_elige(self, tmp_path, monkeypatch):
        from src.fge_reporte.common import gw_loader

        inputs = _layout_insumos(tmp_path, con_rrhh=False)
        archivo = inputs / "rrhh" / "archivo"
        archivo.mkdir()
        pd.DataFrame({"CATEGORIA": [1], "PATERNO": ["X"], "PUESTO": ["Y"]}).to_excel(
            archivo / "ESTRUCTURA.xlsx", index=False
        )
        _patch_rrhh(monkeypatch, inputs)
        with pytest.raises(FileNotFoundError, match="ESTRUCTURA"):
            gw_loader.detectar_archivo_estructura_rrhh(inputs)


class TestDeteccionGW:
    def test_user_download_en_google_workspace(self, tmp_path, monkeypatch):
        import config
        from src.fge_reporte.common import gw_loader

        inputs = tmp_path / "inputs"
        inputs.mkdir()
        gw_dir = inputs / "google_workspace"
        gw_dir.mkdir()
        gw_xlsx = gw_dir / "User_Download_test.xlsx"
        pd.DataFrame(
            {
                "First Name [Required]": ["Ana"],
                "Last Name [Required]": ["Lopez"],
                "Email Address [Required]": ["ana@fiscaliamichoacan.gob.mx"],
            }
        ).to_excel(gw_xlsx, index=False)

        legacy = tmp_path / "empty_legacy"
        legacy.mkdir()
        monkeypatch.setattr(config, "INPUTS_DIR", inputs)
        monkeypatch.setattr(config, "INPUTS_GW_DIR", gw_dir)
        monkeypatch.setattr(config, "INPUTS_LEGACY_RAW_DIR", legacy)
        monkeypatch.setattr(gw_loader, "INPUTS_DIR", inputs)
        monkeypatch.setattr(gw_loader, "INPUTS_GW_DIR", gw_dir)
        monkeypatch.setattr(gw_loader, "INPUTS_LEGACY_RAW_DIR", legacy)

        ruta = gw_loader.detectar_user_download(inputs, None)
        assert ruta.parent.name == "google_workspace"


class TestDeteccionOrganigrama:
    def test_detecta_v5_en_inputs_organigrama(self, tmp_path, monkeypatch):
        from src.fge_reporte.common import gw_loader

        inputs = _layout_insumos(tmp_path)
        _patch_rrhh(monkeypatch, inputs)
        ruta = gw_loader.detectar_archivo_organigrama(inputs, None)
        assert ruta.name == "FGE_Correos_Organigrama_Consolidado_v5.xlsx"

    def test_no_disponible_sin_insumos(self, tmp_path, monkeypatch):
        import config
        from src.fge_reporte.common.gw_loader import consolidado_organigrama_disponible

        vacio = tmp_path / "organigrama"
        vacio.mkdir()
        monkeypatch.setattr(config, "INPUTS_ORGANIGRAMA_DIR", vacio)

        assert consolidado_organigrama_disponible(vacio) is None
