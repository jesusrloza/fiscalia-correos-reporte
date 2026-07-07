"""Tests de detección de insumos (RRHH, GW, consolidado organigrama)."""
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest
from openpyxl import Workbook

from config import RRHH_HEADER_ROW, RRHH_PERSONAL_FILE


def _escribir_rrhh_personal(ruta: Path) -> None:
    wb = Workbook()
    ws = wb.active
    for _ in range(RRHH_HEADER_ROW):
        ws.append([f"meta"])
    ws.append(["Nombre", "CURP", "Puesto", "Estatus"])
    ws.append(["JUAN PEREZ LOPEZ", "CURP123", "PERITO A", "Activo"])
    wb.save(ruta)


def _escribir_estructura_v2(ruta: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.append(["Unidad Responsable", "Correos verificados"])
    ws.append(["UR-1", "area@fiscaliamichoacan.gob.mx"])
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


def _layout_insumos(base: Path, *, con_rrhh: bool = True) -> Path:
    rrhh_dir = base / "rrhh"
    org_dir = base / "organigrama"
    gw_dir = base / "google_workspace"
    rrhh_dir.mkdir(parents=True)
    org_dir.mkdir(parents=True)
    gw_dir.mkdir(parents=True)

    _escribir_estructura_v2(org_dir / "FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx")
    _escribir_user_download(gw_dir / "User_Download_test.csv")
    if con_rrhh:
        _escribir_rrhh_personal(rrhh_dir / RRHH_PERSONAL_FILE)
    return base


class TestDeteccionRRHH:
    def test_prefer_usuarios_activos_sobre_estructura_v2(self, tmp_path, monkeypatch):
        import config
        from src.fge_reporte.common import gw_loader

        inputs = _layout_insumos(tmp_path)
        monkeypatch.setattr(config, "INPUTS_DIR", inputs)
        monkeypatch.setattr(config, "INPUTS_RRHH_DIR", inputs / "rrhh")
        monkeypatch.setattr(config, "INPUTS_ORGANIGRAMA_DIR", inputs / "organigrama")
        monkeypatch.setattr(config, "INPUTS_GW_DIR", inputs / "google_workspace")
        monkeypatch.setattr(gw_loader, "INPUTS_DIR", inputs)
        monkeypatch.setattr(gw_loader, "INPUTS_RRHH_DIR", inputs / "rrhh")
        monkeypatch.setattr(gw_loader, "INPUTS_ORGANIGRAMA_DIR", inputs / "organigrama")
        monkeypatch.setattr(gw_loader, "INPUTS_GW_DIR", inputs / "google_workspace")

        ruta = gw_loader.detectar_archivo_rrhh_personal(inputs)
        assert ruta.name == RRHH_PERSONAL_FILE

    def test_sin_usuarios_activos_no_usa_v2(self, tmp_path, monkeypatch):
        import config
        from src.fge_reporte.common import gw_loader

        inputs = _layout_insumos(tmp_path, con_rrhh=False)
        monkeypatch.setattr(config, "INPUTS_DIR", inputs)
        monkeypatch.setattr(config, "INPUTS_RRHH_DIR", inputs / "rrhh")
        monkeypatch.setattr(gw_loader, "INPUTS_DIR", inputs)
        monkeypatch.setattr(gw_loader, "INPUTS_RRHH_DIR", inputs / "rrhh")

        with pytest.raises(FileNotFoundError, match=RRHH_PERSONAL_FILE):
            gw_loader.detectar_archivo_rrhh_personal(inputs)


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


class TestPreflightOrganigrama:
    def test_asegurar_consolidado_regenera_si_faltan_insumos_ok(self, tmp_path, monkeypatch):
        import config
        from src.reporte_organigrama import _asegurar_consolidado_organigrama

        inputs = _layout_insumos(tmp_path)
        intermedios = tmp_path / "outputs" / "intermedios" / "organigrama"
        intermedios.mkdir(parents=True)

        monkeypatch.setattr(config, "INPUTS_DIR", inputs)
        monkeypatch.setattr(config, "INPUTS_RRHH_DIR", inputs / "rrhh")
        monkeypatch.setattr(config, "INPUTS_ORGANIGRAMA_DIR", inputs / "organigrama")
        monkeypatch.setattr(config, "INPUTS_GW_DIR", inputs / "google_workspace")
        monkeypatch.setattr(config, "OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR", intermedios)
        monkeypatch.setattr(config, "ORGANIGRAMA_FILE", None)
        monkeypatch.setattr(config, "ESTRUCTURA_FILE", None)
        monkeypatch.setattr(config, "USER_DOWNLOAD_FILE", None)

        import src.fge_reporte.common.gw_loader as gw_loader
        monkeypatch.setattr(gw_loader, "INPUTS_DIR", inputs)
        monkeypatch.setattr(gw_loader, "INPUTS_ORGANIGRAMA_DIR", inputs / "organigrama")
        monkeypatch.setattr(gw_loader, "INPUTS_GW_DIR", inputs / "google_workspace")
        monkeypatch.setattr(gw_loader, "OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR", intermedios)

        with patch("src.reporte_organigrama.ejecutar_generacion_consolidado") as mock_gen:
            mock_gen.return_value = {"completo": True}
            _asegurar_consolidado_organigrama(sin_regenerar=False)
            mock_gen.assert_called_once()

    def test_sin_regenerar_falla_si_no_hay_consolidado(self, tmp_path, monkeypatch):
        import config
        from src.reporte_organigrama import _asegurar_consolidado_organigrama

        intermedios = tmp_path / "outputs" / "intermedios" / "organigrama"
        intermedios.mkdir(parents=True)
        monkeypatch.setattr(config, "OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR", intermedios)
        monkeypatch.setattr(config, "ORGANIGRAMA_FILE", None)

        with patch("src.reporte_organigrama.consolidado_organigrama_disponible", return_value=None):
            with pytest.raises(FileNotFoundError, match="consolidado v4"):
                _asegurar_consolidado_organigrama(sin_regenerar=True)
