"""Tests del loader de organigrama v5."""
from pathlib import Path

from openpyxl import Workbook

from src.fge_reporte.organigrama.loader import cargar_organigrama, detectar_header_row

_ENCABEZADOS = [
    "ID", "Unidad Responsable", "Unidad Ejecutora", "Unidad Informante", "Unidad Final",
    "Región", "Nombre(s)", "Ap. Paterno", "Ap. Materno", "Nivel Renglón",
    "Correos Verificados en Google", "Propuestas", "Origen",
]

_FILA = [
    "01.01", "Fiscal General", "Secretaria Particular", None, None, "Morelia",
    "Jose", "Guzman", "Cortes", None,
    "area@fiscaliamichoacan.gob.mx", "propuesta@fiscaliamichoacan.gob.mx", "V5",
]


def _guardar(ruta: Path, *, banner: bool) -> None:
    wb = Workbook()
    ws = wb.active
    if banner:
        ws.append(["Fiscalía General"])
        ws.append(["Directorio v5"])
        ws.append(["Fecha"])
        ws.append([])
    ws.append(_ENCABEZADOS)
    ws.append(_FILA)
    wb.save(ruta)
    wb.close()


def test_header_en_fila_1(tmp_path):
    ruta = tmp_path / "v5.xlsx"
    _guardar(ruta, banner=False)
    assert detectar_header_row(ruta) == 0
    df = cargar_organigrama(ruta=ruta)
    assert len(df) == 1
    assert df.iloc[0]["correos_raw"] == "area@fiscaliamichoacan.gob.mx"
    assert df.iloc[0]["propuestas"] == "propuesta@fiscaliamichoacan.gob.mx"
    assert df.iloc[0]["nivel_renglon"] == "UE"


def test_header_con_banner(tmp_path):
    ruta = tmp_path / "v5_banner.xlsx"
    _guardar(ruta, banner=True)
    assert detectar_header_row(ruta) == 4
    df = cargar_organigrama(ruta=ruta)
    assert len(df) == 1
    assert df.iloc[0]["unidad_responsable"] == "Fiscal General"
