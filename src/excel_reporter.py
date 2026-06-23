"""Generación del reporte Excel consolidado."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from pathlib import Path


# Estilos
_HEADER_FONT = Font(name="Arial", bold=True, color="FFFFFF", size=11)
_HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
_HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)
_CELL_FONT = Font(name="Arial", size=10)
_BORDER = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"), bottom=Side(style="thin"),
)
_PCT_FORMAT = '0.0%'
_NUM_FORMAT = '#,##0'


def _escribir_tabla(ws, datos: list[list], inicio_fila: int = 1, es_header: bool = True):
    """Escribe una tabla con formato en la hoja."""
    for i, fila in enumerate(datos):
        fila_excel = inicio_fila + i
        for j, valor in enumerate(fila):
            celda = ws.cell(row=fila_excel, column=j + 1, value=valor)
            celda.font = _HEADER_FONT if (i == 0 and es_header) else _CELL_FONT
            celda.border = _BORDER
            celda.alignment = Alignment(horizontal="center", vertical="center")
            if i == 0 and es_header:
                celda.fill = _HEADER_FILL


def _ajustar_anchos(ws):
    """Ajusta el ancho de columnas al contenido."""
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max_len + 4, 50)


def generar_excel(
    df: pd.DataFrame,
    resumen: dict,
    periodos: list[tuple],
    ruta_salida: Path,
    fecha_ref,
) -> Path:
    """Genera el reporte Excel completo con múltiples hojas."""
    wb = Workbook()

    # ---- Hoja 1: Resumen Ejecutivo ----
    ws = wb.active
    ws.title = "Resumen Ejecutivo"
    ws.sheet_properties.tabColor = "1F4E79"

    ws.merge_cells("A1:H1")
    ws["A1"] = "FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN"
    ws["A1"].font = Font(name="Arial", bold=True, size=14, color="1F4E79")
    ws["A1"].alignment = Alignment(horizontal="center")

    ws.merge_cells("A2:H2")
    ws["A2"] = "Reporte de Adopción de Correos Institucionales – La Triada"
    ws["A2"].font = Font(name="Arial", bold=True, size=12, color="333333")
    ws["A2"].alignment = Alignment(horizontal="center")

    ws.merge_cells("A3:H3")
    ws["A3"] = f"Fecha de generación: {fecha_ref.strftime('%d/%m/%Y %H:%M')}"
    ws["A3"].font = Font(name="Arial", size=10, italic=True)
    ws["A3"].alignment = Alignment(horizontal="center")

    # Tabla resumen
    encabezados = ["Grupo", "Total", "Con correo", "% Correo", "Con acceso", "% Acceso", "% Acceso/Correo"]
    filas = [encabezados]
    for grupo, m in resumen.items():
        filas.append([
            grupo, m["total"], m["con_correo"],
            f"{m['pct_correo']}%", m["con_acceso"],
            f"{m['pct_acceso']}%", f"{m['pct_acceso_de_correo']}%",
        ])
    _escribir_tabla(ws, filas, inicio_fila=5)

    # Desglose temporal
    fila_inicio = 5 + len(filas) + 2
    ws.cell(row=fila_inicio, column=1, value="Desglose Temporal de Accesos").font = Font(
        name="Arial", bold=True, size=12, color="1F4E79"
    )
    fila_inicio += 1
    enc_temp = ["Grupo"] + [p[0] for p in periodos]
    filas_temp = [enc_temp]
    for grupo, m in resumen.items():
        fila = [grupo] + [m["desglose_temporal"].get(p[0], 0) for p in periodos]
        filas_temp.append(fila)
    _escribir_tabla(ws, filas_temp, inicio_fila=fila_inicio)

    _ajustar_anchos(ws)

    # ---- Hoja 2: Triada Completa ----
    cols_triada = [
        "Nombre", "CURP", "Puesto", "tipo_triada", "Región",
        "email", "last_sign_in", "dias_desde_acceso", "periodo_acceso",
    ]
    cols_rename = {
        "tipo_triada": "Tipo", "email": "Correo", "last_sign_in": "Último Acceso",
        "dias_desde_acceso": "Días sin acceso", "periodo_acceso": "Período",
        "Región": "Región",
    }
    # Filtrar columnas existentes
    cols_existentes = [c for c in cols_triada if c in df.columns]
    df_export = df[cols_existentes].rename(columns=cols_rename)
    if "Días sin acceso" in df_export.columns:
        df_export["Días sin acceso"] = df_export["Días sin acceso"].round(0)

    ws2 = wb.create_sheet("Triada Completa")
    ws2.sheet_properties.tabColor = "2E75B6"
    _escribir_df(ws2, df_export)

    # ---- Hoja 3: Sin Correo ----
    df_sin_correo = df[~df["tiene_correo"]][["Nombre", "CURP", "Puesto", "tipo_triada"]].rename(
        columns={"tipo_triada": "Tipo"}
    )
    ws3 = wb.create_sheet("Sin Correo")
    ws3.sheet_properties.tabColor = "C00000"
    _escribir_df(ws3, df_sin_correo)

    # ---- Hoja 4: Sin Acceso ----
    df_sin_acceso = df[df["tiene_correo"] & ~df["ha_accedido"]][
        ["Nombre", "CURP", "Puesto", "tipo_triada", "email"]
    ].rename(columns={"tipo_triada": "Tipo", "email": "Correo"})
    ws4 = wb.create_sheet("Sin Acceso")
    ws4.sheet_properties.tabColor = "ED7D31"
    _escribir_df(ws4, df_sin_acceso)

    # ---- Hoja 5: Matches Dudosos ----
    df_dudosos = df[df["match_tipo"] == "dudoso"][
        ["Nombre", "nombre_gw_match", "match_score", "tipo_triada"]
    ].rename(columns={
        "nombre_gw_match": "Nombre GW", "match_score": "Similitud %", "tipo_triada": "Tipo"
    })
    if len(df_dudosos) > 0:
        ws5 = wb.create_sheet("Matches Dudosos")
        ws5.sheet_properties.tabColor = "FFC000"
        _escribir_df(ws5, df_dudosos)

    wb.save(ruta_salida)
    print(f"  → Excel guardado: {ruta_salida.name}")
    return ruta_salida


def _escribir_df(ws, df: pd.DataFrame):
    """Escribe un DataFrame en una hoja con formato."""
    # Headers
    for j, col in enumerate(df.columns, 1):
        celda = ws.cell(row=1, column=j, value=col)
        celda.font = _HEADER_FONT
        celda.fill = _HEADER_FILL
        celda.alignment = _HEADER_ALIGN
        celda.border = _BORDER
    # Datos
    for i, (_, row) in enumerate(df.iterrows(), 2):
        for j, val in enumerate(row, 1):
            celda = ws.cell(row=i, column=j, value=val if pd.notna(val) else "")
            celda.font = _CELL_FONT
            celda.border = _BORDER
            celda.alignment = Alignment(horizontal="center", vertical="center")
    _ajustar_anchos(ws)


def generar_excel_dudosos(df: pd.DataFrame, ruta_salida: Path) -> Path | None:
    """Genera archivo separado de matches dudosos si existen."""
    df_dudosos = df[df["match_tipo"] == "dudoso"].copy()
    if df_dudosos.empty:
        print("  → Sin matches dudosos, no se genera archivo.")
        return None

    cols = ["Nombre", "nombre_gw_match", "match_score", "tipo_triada", "CURP"]
    cols = [c for c in cols if c in df_dudosos.columns]
    df_export = df_dudosos[cols].rename(columns={
        "nombre_gw_match": "Nombre en Google Workspace",
        "match_score": "Similitud %",
        "tipo_triada": "Tipo",
    })

    wb = Workbook()
    ws = wb.active
    ws.title = "Matches Dudosos"
    _escribir_df(ws, df_export)
    wb.save(ruta_salida)
    print(f"  → Matches dudosos: {ruta_salida.name} ({len(df_export)} registros)")
    return ruta_salida
