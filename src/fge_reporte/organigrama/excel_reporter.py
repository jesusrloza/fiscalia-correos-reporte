"""Reportes Excel del organigrama."""
import pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from src.fge_reporte.organigrama.hierarchy import etiqueta_ambito_nivel

_COLOR_AZUL_FGE = "1F4E79"
_COLOR_AZUL_CLARO = "2E75B6"
_COLOR_GRIS_LIGHT = "F9FBFD"
_COLOR_TOTAL_FILL = "E8EEF5"
_FONT_HEADER = Font(name="Arial", size=11, bold=True, color="FFFFFF")
_FONT_CELL = Font(name="Arial", size=10)
_FONT_TOTAL = Font(name="Arial", size=10, bold=True)
_FILL_HEADER = PatternFill(start_color=_COLOR_AZUL_FGE, end_color=_COLOR_AZUL_FGE, fill_type="solid")
_FILL_ZEBRA = PatternFill(start_color=_COLOR_GRIS_LIGHT, end_color=_COLOR_GRIS_LIGHT, fill_type="solid")
_FILL_TOTAL = PatternFill(start_color=_COLOR_TOTAL_FILL, end_color=_COLOR_TOTAL_FILL, fill_type="solid")
_BORDER_THIN = Border(
    left=Side(style="thin", color="D9D9D9"), right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"), bottom=Side(style="thin", color="D9D9D9"),
)


def _escribir_df(ws, df: pd.DataFrame, tab_color: str = _COLOR_AZUL_CLARO):
    ws.sheet_properties.tabColor = tab_color
    for col_idx, col_name in enumerate(df.columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = _FONT_HEADER
        cell.fill = _FILL_HEADER
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = _BORDER_THIN
    for row_idx, (_, row) in enumerate(df.iterrows(), 2):
        for col_idx, val in enumerate(row, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value="" if pd.isna(val) else val)
            cell.font = _FONT_CELL
            cell.border = _BORDER_THIN
            if row_idx % 2 == 1:
                cell.fill = _FILL_ZEBRA
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        ws.column_dimensions[letter].width = min(max(len(str(c.value or "")) for c in col) + 4, 45)


def generar_excel_clasificados(
    df_por_unidad: pd.DataFrame,
    df_por_correo: pd.DataFrame,
    ruta_salida: Path,
) -> Path:
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "PorUnidad"
    _escribir_df(ws1, df_por_unidad)

    ws2 = wb.create_sheet("PorCorreo")
    _escribir_df(ws2, df_por_correo)

    dudosos = df_por_correo[df_por_correo["clasificacion"] == "dudoso"]
    ws3 = wb.create_sheet("Dudosos")
    _escribir_df(ws3, dudosos if not dudosos.empty else pd.DataFrame(columns=df_por_correo.columns), "FFC000")

    wb.save(ruta_salida)
    print(f"  -> Excel clasificados: {ruta_salida.name}")
    return ruta_salida


def generar_excel_cruce(df: pd.DataFrame, ruta_salida: Path) -> Path:
    export = df.copy()
    export["Tiene Correo de Área"] = export["tiene_correo_area"].map({True: "Sí", False: "No"})
    export["En Google"] = export["en_gw"].map({True: "Sí", False: "No"})
    export["Ha Accedido"] = export["ha_accedido"].map({True: "Sí", False: "No"})
    cols = [
        "unidad_responsable", "unidad_ejecutora", "unidad_informante", "unidad_final",
        "nivel_renglon", "nombre", "apellido_paterno", "apellido_materno",
        "unidad_efectiva", "nivel",
        "correos_raw", "correos_area", "correos_nominal", "Tiene Correo de Área",
        "correo_area_referencia", "En Google", "Ha Accedido", "periodo_acceso",
    ]
    cols = [c for c in cols if c in export.columns]
    wb = Workbook()
    ws = wb.active
    ws.title = "Cruce Completo"
    _escribir_df(ws, export[cols].rename(columns={
        "unidad_responsable": "Unidad Responsable",
        "unidad_ejecutora": "Unidad Ejecutora",
        "unidad_informante": "Unidad Informante",
        "unidad_final": "Unidad Final",
        "nivel_renglon": "Nivel Renglón",
        "nombre": "Nombre(s)",
        "apellido_paterno": "Ap. Paterno",
        "apellido_materno": "Ap. Materno",
        "unidad_efectiva": "Unidad Efectiva",
        "nivel": "Nivel",
        "correos_raw": "Correos Consolidado",
        "correos_area": "Correos de Área",
        "correos_nominal": "Correos Nominales",
        "correo_area_referencia": "Correo Área Referencia",
        "periodo_acceso": "Frecuencia de Acceso",
    }))
    wb.save(ruta_salida)
    print(f"  -> Excel cruce organigrama: {ruta_salida.name}")
    return ruta_salida


def generar_excel_analisis(resumen: dict, cobertura: dict, periodos, ruta_salida: Path, fecha_ref, nivel_config: str = "UI") -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Resumen"
    ws["A1"] = "Diagnóstico de Correos por Estructura Orgánica"
    ws["A1"].font = Font(name="Arial", size=15, bold=True, color=_COLOR_AZUL_FGE)
    ws["A2"] = f"Fecha: {fecha_ref.strftime('%d/%m/%Y %H:%M')}"
    ws["A3"] = f"Ámbito: {etiqueta_ambito_nivel(nivel_config)}"
    ws["A4"] = "Indicadores de cobertura con correo de área"
    ws["A5"], ws["B5"] = "Total unidades (universo)", cobertura["total_unidades"]
    ws["A6"], ws["B6"] = "Con correo de área", cobertura["con_correo_area"]
    ws["A7"], ws["B7"] = "Cobertura %", cobertura["pct_correo_area"] / 100
    ws["B7"].number_format = "0.0%"
    ws["A8"], ws["B8"] = "Solo correo nominal", cobertura["solo_nominal"]
    ws["A9"], ws["B9"] = "Sin correo de área", cobertura["sin_correo_area"]

    ws["A11"] = "Embudo por nivel jerárquico"
    headers = ["Grupo", "Universo", "Con correo área en GW", "Cobertura %", "Con acceso", "Adopción %"]
    for i, h in enumerate(headers, 1):
        ws.cell(row=12, column=i, value=h).font = _FONT_HEADER
        ws.cell(row=12, column=i).fill = _FILL_HEADER

    row = 13
    for key, label in [
        ("General", "Total General"), ("UR", "Unidad Responsable"),
        ("UE", "Unidad Ejecutora"), ("UI", "Unidad Informante"), ("UF", "Unidad Final"),
    ]:
        if key not in resumen:
            continue
        m = resumen[key]
        vals = [label, m["total"], m["con_correo"], m["pct_correo"] / 100, m["con_acceso"], m["pct_acceso_de_correo"] / 100]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(row=row, column=c, value=v)
            cell.font = _FONT_CELL
            if c in (4, 6):
                cell.number_format = "0.0%"
        row += 1

    wb.save(ruta_salida)
    print(f"  -> Excel análisis organigrama: {ruta_salida.name}")
    return ruta_salida


def generar_excel_brechas(df: pd.DataFrame, ruta_sin_area: Path, ruta_sin_acceso: Path):
    sin_area = df[~df["tiene_correo_area"] | df["solo_nominal"]][[
        "unidad_responsable", "unidad_efectiva", "nivel", "correos_raw", "correos_nominal", "nombres_nominales"
    ]]
    wb1 = Workbook()
    ws1 = wb1.active
    ws1.title = "Sin Correo de Área"
    _escribir_df(ws1, sin_area.rename(columns={
        "unidad_responsable": "Unidad Responsable",
        "unidad_efectiva": "Unidad Efectiva",
        "nivel": "Nivel",
        "correos_raw": "Correos en consolidado",
        "correos_nominal": "Correos nominales detectados",
        "nombres_nominales": "Nombres en Google Workspace",
    }), "C00000")
    wb1.save(ruta_sin_area)

    sin_acceso = df[df["tiene_correo_area"] & df["en_gw"] & ~df["ha_accedido"]][[
        "unidad_responsable", "unidad_efectiva", "correo_area_referencia", "nivel"
    ]]
    wb2 = Workbook()
    ws2 = wb2.active
    ws2.title = "Correo Área Sin Acceso"
    _escribir_df(ws2, sin_acceso.rename(columns={
        "unidad_responsable": "Unidad Responsable",
        "unidad_efectiva": "Unidad Efectiva",
        "correo_area_referencia": "Correo de Área",
        "nivel": "Nivel",
    }), "ED7D31")
    wb2.save(ruta_sin_acceso)
    print(f"  -> Excel brechas: {ruta_sin_area.name}, {ruta_sin_acceso.name}")
