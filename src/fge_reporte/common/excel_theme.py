"""Estilos compartidos para reportes Excel FGE."""
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

COLOR_AZUL_FGE = "1F4E79"
COLOR_AZUL_CLARO = "2E75B6"
COLOR_GRIS_LIGHT = "F9FBFD"
COLOR_TOTAL_FILL = "E8EEF5"

FONT_HEADER = Font(name="Arial", size=11, bold=True, color="FFFFFF")
FONT_CELL = Font(name="Arial", size=10)
FONT_TOTAL = Font(name="Arial", size=10, bold=True)
FONT_TITLE = Font(name="Arial", size=15, bold=True, color=COLOR_AZUL_FGE)
FONT_SUBTITLE = Font(name="Arial", size=10, italic=True, color="555555")

FILL_HEADER = PatternFill(start_color=COLOR_AZUL_FGE, end_color=COLOR_AZUL_FGE, fill_type="solid")
FILL_ZEBRA = PatternFill(start_color=COLOR_GRIS_LIGHT, end_color=COLOR_GRIS_LIGHT, fill_type="solid")
FILL_TOTAL = PatternFill(start_color=COLOR_TOTAL_FILL, end_color=COLOR_TOTAL_FILL, fill_type="solid")

BORDER_THIN = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9"),
)
BORDER_TOTAL = Border(
    top=Side(style="thin", color=COLOR_AZUL_FGE),
    bottom=Side(style="double", color=COLOR_AZUL_FGE),
)

ALIGN_LEFT = Alignment(horizontal="left", vertical="center")
ALIGN_CENTER = Alignment(horizontal="center", vertical="center")


def escribir_df(ws, df, tab_color: str = COLOR_AZUL_CLARO, max_width: int = 50):
    import pandas as pd

    ws.sheet_properties.tabColor = tab_color
    for col_idx, col_name in enumerate(df.columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CENTER
        cell.border = BORDER_THIN
    for row_idx, (_, row) in enumerate(df.iterrows(), 2):
        for col_idx, val in enumerate(row, 1):
            if isinstance(val, (list, dict)):
                cell_val = str(val)
            elif pd.isna(val):
                cell_val = ""
            else:
                cell_val = val
            cell = ws.cell(row=row_idx, column=col_idx, value=cell_val)
            cell.font = FONT_CELL
            cell.border = BORDER_THIN
            if row_idx % 2 == 1:
                cell.fill = FILL_ZEBRA
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        ws.column_dimensions[letter].width = min(max(len(str(c.value or "")) for c in col) + 4, max_width)


def escribir_hoja_cruce(ws, df, tab_color_hex: str, max_width: int = 45):
    """DataFrame plano con formato avanzado (triada cruce)."""
    import pandas as pd

    ws.sheet_properties.tabColor = tab_color_hex
    ws.views.sheetView[0].showGridLines = True

    for col_idx, col_name in enumerate(df.columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CENTER
        cell.border = BORDER_THIN

    for row_idx, (_, row) in enumerate(df.iterrows(), 2):
        for col_idx, val in enumerate(row, 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            if pd.isna(val):
                cell.value = ""
            elif isinstance(val, (int, float)) and not isinstance(val, bool):
                cell.value = val
                col_name_lower = str(df.columns[col_idx - 1]).lower()
                if "similitud" in col_name_lower or "%" in col_name_lower:
                    cell.number_format = "0.0"
                elif "días" in col_name_lower or "dias" in col_name_lower:
                    cell.number_format = "#,##0"
            else:
                cell.value = str(val)

            cell.font = FONT_CELL
            cell.border = BORDER_THIN
            col_name_lower = str(df.columns[col_idx - 1]).lower()
            cell.alignment = ALIGN_LEFT if any(k in col_name_lower for k in ["nombre", "área", "area", "puesto"]) else ALIGN_CENTER
            if row_idx % 2 == 1:
                cell.fill = FILL_ZEBRA

    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        ws.column_dimensions[letter].width = min(max(len(str(c.value or "")) for c in col) + 4, max_width)
