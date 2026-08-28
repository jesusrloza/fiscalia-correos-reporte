"""Excel institucional del consolidado v5."""
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.fge_reporte.organigrama.consolidado.excel_theme import (
    BORDER_COLOR,
    DARK_BLUE,
    DARK_GRAY,
    MED_BLUE,
    MED_GRAY,
    VERY_LIGHT_BLUE,
    WHITE,
    fecha_larga_es,
)

ENCABEZADOS_V5 = [
    "ID",
    "Unidad Responsable",
    "Unidad Ejecutora",
    "Unidad Informante",
    "Unidad Final",
    "Región",
    "Nombre(s)",
    "Ap. Paterno",
    "Ap. Materno",
    "Nivel Renglón",
    "Correos Verificados en Google",
    "Propuestas",
    "Origen",
]

COL_WIDTHS = {
    "ID": 14,
    "Unidad Responsable": 38,
    "Unidad Ejecutora": 46,
    "Unidad Informante": 48,
    "Unidad Final": 48,
    "Región": 16,
    "Nombre(s)": 20,
    "Ap. Paterno": 16,
    "Ap. Materno": 16,
    "Nivel Renglón": 12,
    "Correos Verificados en Google": 48,
    "Propuestas": 42,
    "Origen": 22,
}

_EMAIL_COLS = {"Correos Verificados en Google", "Propuestas"}


def escribir_consolidado_v5(filas: list[dict], ruta_salida, stats: dict) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Correos Consolidados"

    headers = ENCABEZADOS_V5
    ncols = len(headers)
    last_col = get_column_letter(ncols)

    thin_border = Border(
        left=Side(style="thin", color=BORDER_COLOR),
        right=Side(style="thin", color=BORDER_COLOR),
        top=Side(style="thin", color=BORDER_COLOR),
        bottom=Side(style="thin", color=BORDER_COLOR),
    )
    header_fill = PatternFill(start_color=DARK_BLUE, end_color=DARK_BLUE, fill_type="solid")
    alt_fill = PatternFill(start_color=VERY_LIGHT_BLUE, end_color=VERY_LIGHT_BLUE, fill_type="solid")
    plain_fill = PatternFill(start_color=WHITE, end_color=WHITE, fill_type="solid")

    ws.merge_cells(f"A1:{last_col}1")
    ws["A1"].value = "Fiscalía General del Estado de Michoacán"
    ws["A1"].font = Font(name="Calibri", size=14, bold=True, color=DARK_BLUE)
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30

    ws.merge_cells(f"A2:{last_col}2")
    ws["A2"].value = "Directorio de Correos de Organigrama — Estructura 2026 (v5)"
    ws["A2"].font = Font(name="Calibri", size=11, color=MED_BLUE)
    ws["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 22

    ahora = datetime.now()
    ws.merge_cells(f"A3:{last_col}3")
    ws["A3"].value = (
        f"Fecha de generación: {fecha_larga_es(ahora)}  ·  "
        f"Registros totales: {stats.get('total', len(filas))}  ·  "
        f"Con correo verificado en Google: {stats.get('con_correo', 0)}  ·  "
        f"Con propuestas: {stats.get('con_propuestas', 0)}  ·  "
        f"Inferidos GW: {stats.get('inferidos', 0)}  ·  "
        f"Google Admin: {stats.get('total_google', 0)} cuentas"
    )
    ws["A3"].font = Font(name="Calibri", size=9, italic=True, color=MED_GRAY)
    ws["A3"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws["A3"].border = Border(bottom=Side(style="medium", color="D6E4F0"))
    ws.row_dimensions[3].height = 20
    ws.row_dimensions[4].height = 6

    header_row = 5
    header_font = Font(name="Calibri", size=10, bold=True, color=WHITE)
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col_idx, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(
            left=Side(style="thin", color=MED_BLUE),
            right=Side(style="thin", color=MED_BLUE),
            top=Side(style="thin", color=MED_BLUE),
            bottom=Side(style="thin", color=MED_BLUE),
        )
    ws.row_dimensions[header_row].height = 32

    data_start = 6
    data_font = Font(name="Calibri", size=10, color=DARK_GRAY)
    email_font = Font(name="Calibri", size=9, color="1A5276")

    for row_idx, row_data in enumerate(filas):
        excel_row = data_start + row_idx
        fill = alt_fill if row_idx % 2 == 1 else plain_fill
        for col_idx, h in enumerate(headers, 1):
            val = row_data.get(h, "")
            if val is None or str(val).strip().lower() in ("nan", "none"):
                val = ""
            cell = ws.cell(row=excel_row, column=col_idx, value=val)
            cell.border = thin_border
            cell.fill = fill
            if h in _EMAIL_COLS:
                cell.font = email_font
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
            elif h in ("Nivel Renglón", "ID"):
                cell.font = data_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.font = data_font
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
        ws.row_dimensions[excel_row].height = 22

    for col_idx, h in enumerate(headers, 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = COL_WIDTHS.get(h, 18)

    last_row = data_start + len(filas) - 1 if filas else data_start
    ws.freeze_panes = f"A{data_start}"
    ws.auto_filter.ref = f"A{header_row}:{last_col}{max(last_row, header_row)}"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1

    wb.save(str(ruta_salida))
