"""Generación de reportes Excel para la adopción de correos."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from pathlib import Path

from src.fge_reporte.common.excel_theme import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    BORDER_THIN,
    BORDER_TOTAL,
    COLOR_AZUL_CLARO,
    COLOR_AZUL_FGE,
    FILL_HEADER,
    FILL_TOTAL,
    FILL_ZEBRA,
    FONT_CELL,
    FONT_HEADER,
    FONT_SUBTITLE,
    FONT_TITLE,
    FONT_TOTAL,
    escribir_hoja_cruce,
)


def generar_excel_cruce(df: pd.DataFrame, ruta_salida: Path) -> Path:
    """Genera un archivo Excel plano (compilación de matches) ideal para tablas dinámicas."""
    wb = Workbook()

    tipo_map = {"MP": "AMP", "PDI": "PDI", "Perito": "SP"}
    df_cruce = df.copy()
    df_cruce["Puesto Simplificado"] = df_cruce["tipo_triada"].map(tipo_map)
    df_cruce["Tiene Correo"] = df_cruce["tiene_correo"].map({True: "Sí", False: "No"})
    df_cruce["Ha Accedido"] = df_cruce["ha_accedido"].map({True: "Sí", False: "No"})
    df_cruce["Frecuencia de Acceso"] = df_cruce.apply(
        lambda r: r["periodo_acceso"] if r["tiene_correo"] else "Sin correo", axis=1
    )
    match_map = {"seguro": "Seguro", "dudoso": "Dudoso", "sin_match": "Sin cruce"}
    df_cruce["Calidad del cruce"] = df_cruce["match_tipo"].map(match_map)
    metodo_map = {
        "curp_exacto": "CURP exacto",
        "nombre_exacto": "Nombre exacto",
        "fuzzy": "Fuzzy",
        "sin_match": "Sin cruce",
    }
    if "metodo_cruce" in df_cruce.columns:
        df_cruce["Método de cruce"] = df_cruce["metodo_cruce"].map(metodo_map).fillna(df_cruce["metodo_cruce"])
    if "emails" in df_cruce.columns:
        df_cruce["Correos nominales"] = df_cruce["emails"].apply(
            lambda v: "; ".join(str(x) for x in v if x) if isinstance(v, list) else ("" if pd.isna(v) else str(v))
        )

    cols_map = {
        "CURP": "CURP",
        "Nombre": "Nombre (RRHH)",
        "Puesto": "Puesto (RRHH)",
        "Puesto Simplificado": "Puesto Simplificado",
        "Estatus": "Estatus (RRHH)",
        "Región": "Región (RRHH)",
        "Área": "Área (RRHH)",
        "ruta_referencia": "Ruta (referencia)",
        "Tiene Correo": "Tiene Correo",
        "email": "Correo Institucional",
        "Correos nominales": "Correos nominales",
        "Ha Accedido": "Ha Accedido",
        "last_sign_in": "Último Acceso (Google)",
        "dias_desde_acceso": "Días sin Acceso",
        "Frecuencia de Acceso": "Frecuencia de Acceso",
        "Calidad del cruce": "Calidad del cruce",
        "Método de cruce": "Método de cruce",
        "match_score": "Similitud % (Fuzzy Match)",
        "match_score_apellido": "Similitud Apellidos %",
        "nombre_gw_match": "Nombre en Google Workspace",
    }

    cols_existentes = [c for c in cols_map.keys() if c in df_cruce.columns]
    df_export = df_cruce[cols_existentes].rename(columns=cols_map)
    if "Calidad del cruce" not in df_export.columns and "Calidad del Match" in df_cruce.columns:
        df_export["Calidad del cruce"] = df_cruce["Calidad del cruce"]

    ws1 = wb.active
    ws1.title = "Cruce Completo"
    escribir_hoja_cruce(ws1, df_export, COLOR_AZUL_CLARO)

    df_dudosos = df_export[df_export["Calidad del cruce"] == "Dudoso"]
    ws2 = wb.create_sheet("Matches Dudosos")
    escribir_hoja_cruce(ws2, df_dudosos, "FFC000")

    df_sin_correo = df_export[df_export["Tiene Correo"] == "No"]
    cols_sin_correo = [
        c for c in [
            "CURP", "Nombre (RRHH)", "Puesto (RRHH)", "Puesto Simplificado",
            "Estatus (RRHH)", "Región (RRHH)", "Área (RRHH)", "Ruta (referencia)",
        ]
        if c in df_sin_correo.columns
    ]
    ws3 = wb.create_sheet("Sin Correo")
    escribir_hoja_cruce(ws3, df_sin_correo[cols_sin_correo], "C00000")

    df_sin_acceso = df_export[(df_export["Tiene Correo"] == "Sí") & (df_export["Ha Accedido"] == "No")]
    cols_sin_acceso = [
        c for c in [
            "CURP", "Nombre (RRHH)", "Puesto (RRHH)", "Puesto Simplificado",
            "Correo Institucional", "Región (RRHH)", "Área (RRHH)", "Ruta (referencia)",
        ]
        if c in df_sin_acceso.columns
    ]
    ws4 = wb.create_sheet("Con Correo Sin Acceso")
    escribir_hoja_cruce(ws4, df_sin_acceso[cols_sin_acceso], "ED7D31")

    wb.save(ruta_salida)
    print(f"  -> Excel de cruce guardado: {ruta_salida.name}")
    return ruta_salida


def generar_excel_analisis(
    resumen: dict,
    periodos: list[tuple],
    ruta_salida: Path,
    fecha_ref,
) -> Path:
    """Genera un archivo Excel con el análisis ejecutivo y tablas consolidadas formateadas."""
    wb = Workbook()

    ws = wb.active
    ws.title = "Resumen de Adopción"
    ws.sheet_properties.tabColor = COLOR_AZUL_FGE
    ws.views.sheetView[0].showGridLines = True

    ws["A1"] = "FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN"
    ws["A1"].font = FONT_TITLE
    ws["A2"] = "Diagnóstico de Adopción y Uso de Correos Institucionales"
    ws["A2"].font = Font(name="Arial", size=12, bold=True, color="333333")
    ws["A3"] = f"Fecha del análisis: {fecha_ref.strftime('%d/%m/%Y %H:%M')}"
    ws["A3"].font = FONT_SUBTITLE

    ws["A5"] = "1. INDICADORES DE COBERTURA Y ADOPCIÓN POR PUESTO"
    ws["A5"].font = Font(name="Arial", size=11, bold=True, color=COLOR_AZUL_FGE)

    headers_res = [
        "Puesto de la Triada", "Universo RH", "Correos Creados",
        "Cobertura %", "Con Acceso Activo", "Adopción / Correo %",
        "Adopción / Universo %", "Sin Correo (Gap)", "Con Correo Sin Acceso",
    ]

    for c_idx, h in enumerate(headers_res, 1):
        cell = ws.cell(row=6, column=c_idx, value=h)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CENTER
        cell.border = BORDER_THIN

    roles_names = {
        "MP": "Agente del Ministerio Público (AMP)",
        "PDI": "Policía de Investigación (PDI)",
        "Perito": "Servicios Periciales (SP)",
    }

    row_idx = 7
    for key, name in roles_names.items():
        if key in resumen:
            m = resumen[key]
            vals = [
                name, m["total"], m["con_correo"],
                m["con_correo"] / m["total"] if m["total"] else 0.0,
                m["con_acceso"],
                m["con_acceso"] / m["con_correo"] if m["con_correo"] else 0.0,
                m["con_acceso"] / m["total"] if m["total"] else 0.0,
                m["total"] - m["con_correo"],
                m["con_correo"] - m["con_acceso"],
            ]
            for c_idx, val in enumerate(vals, 1):
                cell = ws.cell(row=row_idx, column=c_idx, value=val)
                cell.font = FONT_CELL
                cell.border = BORDER_THIN
                cell.alignment = ALIGN_LEFT if c_idx == 1 else ALIGN_CENTER
                if c_idx in [2, 3, 5, 8, 9]:
                    cell.number_format = "#,##0"
                elif c_idx in [4, 6, 7]:
                    cell.number_format = "0.0%"
                if row_idx % 2 == 1:
                    cell.fill = FILL_ZEBRA
            row_idx += 1

    m_gen = resumen["General"]
    total_vals = [
        "Total General", m_gen["total"], m_gen["con_correo"],
        m_gen["con_correo"] / m_gen["total"] if m_gen["total"] else 0.0,
        m_gen["con_acceso"],
        m_gen["con_acceso"] / m_gen["con_correo"] if m_gen["con_correo"] else 0.0,
        m_gen["con_acceso"] / m_gen["total"] if m_gen["total"] else 0.0,
        m_gen["total"] - m_gen["con_correo"],
        m_gen["con_correo"] - m_gen["con_acceso"],
    ]
    for c_idx, val in enumerate(total_vals, 1):
        cell = ws.cell(row=row_idx, column=c_idx, value=val)
        cell.font = FONT_TOTAL
        cell.fill = FILL_TOTAL
        cell.border = BORDER_TOTAL
        cell.alignment = ALIGN_LEFT if c_idx == 1 else ALIGN_CENTER
        if c_idx in [2, 3, 5, 8, 9]:
            cell.number_format = "#,##0"
        elif c_idx in [4, 6, 7]:
            cell.number_format = "0.0%"

    start_row_t2 = row_idx + 3
    ws.cell(row=start_row_t2, column=1, value="2. FRECUENCIA DE ACCESO (EMPLEADOS QUE SÍ ACCEDIERON)").font = Font(
        name="Arial", size=11, bold=True, color=COLOR_AZUL_FGE
    )

    headers_t2 = ["Puesto de la Triada", "Con Acceso Activo", "Última semana", "Último mes", "Últimos 6 meses", "Último año", "Más de un año"]
    header_row_t2 = start_row_t2 + 1

    for c_idx, h in enumerate(headers_t2, 1):
        cell = ws.cell(row=header_row_t2, column=c_idx, value=h)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CENTER
        cell.border = BORDER_THIN

    row_idx_t2 = header_row_t2 + 1
    for key, name in roles_names.items():
        if key in resumen:
            m = resumen[key]
            vals = [name, m["con_acceso"]] + [m["desglose_temporal"].get(p[0], 0) for p in periodos]
            for c_idx, val in enumerate(vals, 1):
                cell = ws.cell(row=row_idx_t2, column=c_idx, value=val)
                cell.font = FONT_CELL
                cell.border = BORDER_THIN
                cell.alignment = ALIGN_LEFT if c_idx == 1 else ALIGN_CENTER
                if c_idx >= 2:
                    cell.number_format = "#,##0"
                if row_idx_t2 % 2 == 1:
                    cell.fill = FILL_ZEBRA
            row_idx_t2 += 1

    total_vals_t2 = ["Total General", m_gen["con_acceso"]] + [m_gen["desglose_temporal"].get(p[0], 0) for p in periodos]
    for c_idx, val in enumerate(total_vals_t2, 1):
        cell = ws.cell(row=row_idx_t2, column=c_idx, value=val)
        cell.font = FONT_TOTAL
        cell.fill = FILL_TOTAL
        cell.border = BORDER_TOTAL
        cell.alignment = ALIGN_LEFT if c_idx == 1 else ALIGN_CENTER
        if c_idx >= 2:
            cell.number_format = "#,##0"

    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        ws.column_dimensions[letter].width = min(max(len(str(c.value or "")) for c in col) + 4, 45)

    wb.save(ruta_salida)
    print(f"  -> Excel de análisis guardado: {ruta_salida.name}")
    return ruta_salida


def generar_excel_dudosos(df: pd.DataFrame, ruta_salida: Path) -> Path | None:
    """Genera un archivo separado de matches dudosos si existen (retrocompatibilidad)."""
    df_dudosos = df[df["match_tipo"] == "dudoso"].copy()
    if df_dudosos.empty:
        return None

    tipo_map = {"MP": "AMP", "PDI": "PDI", "Perito": "SP"}
    df_dudosos["Puesto Simplificado"] = df_dudosos["tipo_triada"].map(tipo_map)
    df_dudosos["Similitud %"] = df_dudosos["match_score"]

    cols = ["CURP", "Nombre", "Puesto", "Puesto Simplificado", "nombre_gw_match", "Similitud %"]
    cols_rename = {
        "Nombre": "Nombre (RRHH)",
        "Puesto": "Puesto (RRHH)",
        "nombre_gw_match": "Nombre en Google Workspace",
    }

    df_export = df_dudosos[cols].rename(columns=cols_rename)

    wb = Workbook()
    ws = wb.active
    ws.title = "Matches Dudosos"
    escribir_hoja_cruce(ws, df_export, "FFC000")
    wb.save(ruta_salida)
    print(f"  -> Archivo de dudosos guardado: {ruta_salida.name}")
    return ruta_salida
