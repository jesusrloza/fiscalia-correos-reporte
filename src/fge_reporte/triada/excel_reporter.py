"""Generación de reportes Excel para la adopción de correos."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from pathlib import Path

# ── Colores y Estilos FGE ──────────────────────────────
_COLOR_AZUL_FGE = "1F4E79"       # Azul Marino FGE
_COLOR_AZUL_CLARO = "2E75B6"     # Azul Medio
_COLOR_GRIS_LIGHT = "F9FBFD"     # Fondo zebra azul muy tenue
_COLOR_TOTAL_FILL = "E8EEF5"     # Fondo de fila de total

_FONT_TITLE = Font(name="Arial", size=15, bold=True, color=_COLOR_AZUL_FGE)
_FONT_SUBTITLE = Font(name="Arial", size=10, italic=True, color="555555")
_FONT_HEADER = Font(name="Arial", size=11, bold=True, color="FFFFFF")
_FONT_CELL = Font(name="Arial", size=10)
_FONT_TOTAL = Font(name="Arial", size=10, bold=True)

_FILL_HEADER = PatternFill(start_color=_COLOR_AZUL_FGE, end_color=_COLOR_AZUL_FGE, fill_type="solid")
_FILL_ZEBRA = PatternFill(start_color=_COLOR_GRIS_LIGHT, end_color=_COLOR_GRIS_LIGHT, fill_type="solid")
_FILL_TOTAL = PatternFill(start_color=_COLOR_TOTAL_FILL, end_color=_COLOR_TOTAL_FILL, fill_type="solid")

_BORDER_THIN = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9")
)
_BORDER_TOTAL = Border(
    top=Side(style="thin", color="1F4E79"),
    bottom=Side(style="double", color="1F4E79")
)

_ALIGN_LEFT = Alignment(horizontal="left", vertical="center")
_ALIGN_CENTER = Alignment(horizontal="center", vertical="center")


def _escribir_hoja_cruce(ws, df: pd.DataFrame, tab_color_hex: str):
    """Ayudante para escribir un DataFrame plano en una hoja con formato."""
    ws.sheet_properties.tabColor = tab_color_hex
    ws.views.sheetView[0].showGridLines = True
    
    # Escribir encabezados
    for col_idx, col_name in enumerate(df.columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = _FONT_HEADER
        cell.fill = _FILL_HEADER
        cell.alignment = _ALIGN_CENTER
        cell.border = _BORDER_THIN
        
    # Escribir datos
    for row_idx, (_, row) in enumerate(df.iterrows(), 2):
        for col_idx, val in enumerate(row, 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            
            # Formatear el valor según el tipo
            if pd.isna(val):
                cell.value = ""
            elif isinstance(val, (int, float)) and not isinstance(val, bool):
                cell.value = val
                # Detectar formateos especiales por nombre de columna
                col_name_lower = str(df.columns[col_idx-1]).lower()
                if "similitud" in col_name_lower or "%" in col_name_lower:
                    cell.number_format = '0.0'
                elif "días" in col_name_lower or "dias" in col_name_lower:
                    cell.number_format = '#,##0'
            else:
                cell.value = str(val)
                
            cell.font = _FONT_CELL
            cell.border = _BORDER_THIN
            
            # Alineación por tipo de columna
            col_name_lower = str(df.columns[col_idx-1]).lower()
            if any(k in col_name_lower for k in ["nombre", "área", "area", "puesto"]):
                cell.alignment = _ALIGN_LEFT
            else:
                cell.alignment = _ALIGN_CENTER
                
            # Zebra alternating colors
            if row_idx % 2 == 1:
                cell.fill = _FILL_ZEBRA
                
    # Autoajustar anchos de columnas
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max_len + 4, 45)


def generar_excel_cruce(df: pd.DataFrame, ruta_salida: Path) -> Path:
    """Genera un archivo Excel plano (compilación de matches) ideal para tablas dinámicas."""
    wb = Workbook()
    
    # 1. Mapear y preparar columnas de interés para el cruce
    tipo_map = {"MP": "AMP", "PDI": "PDI", "Perito": "SP"}
    df_cruce = df.copy()
    df_cruce["Puesto Simplificado"] = df_cruce["tipo_triada"].map(tipo_map)
    df_cruce["Tiene Correo"] = df_cruce["tiene_correo"].map({True: "Sí", False: "No"})
    df_cruce["Ha Accedido"] = df_cruce["ha_accedido"].map({True: "Sí", False: "No"})
    
    # Clasificación temporal amigable para el usuario
    df_cruce["Frecuencia de Acceso"] = df_cruce.apply(
        lambda r: r["periodo_acceso"] if r["tiene_correo"] else "Sin correo", axis=1
    )
    
    match_map = {"seguro": "Seguro", "dudoso": "Dudoso", "sin_match": "Sin match"}
    df_cruce["Calidad del Match"] = df_cruce["match_tipo"].map(match_map)
    
    # Mapeo de columnas con nombres limpios
    cols_map = {
        "CURP": "CURP",
        "Nombre": "Nombre (RRHH)",
        "Puesto": "Puesto (RRHH)",
        "Puesto Simplificado": "Puesto Simplificado",
        "Estatus": "Estatus (RRHH)",
        "Región": "Región (RRHH)",
        "Área": "Área (RRHH)",
        "Tiene Correo": "Tiene Correo",
        "email": "Correo Institucional",
        "Ha Accedido": "Ha Accedido",
        "last_sign_in": "Último Acceso (Google)",
        "dias_desde_acceso": "Días sin Acceso",
        "Frecuencia de Acceso": "Frecuencia de Acceso",
        "Calidad del Match": "Calidad del Match",
        "match_score": "Similitud % (Fuzzy Match)",
        "match_score_apellido": "Similitud Apellidos %",
        "nombre_gw_match": "Nombre en Google Workspace"
    }
    
    # Filtrar columnas y exportar
    cols_existentes = [c for c in cols_map.keys() if c in df_cruce.columns]
    df_export = df_cruce[cols_existentes].rename(columns=cols_map)
    
    # Hoja 1: Cruce Completo (Todos los registros de la triada)
    ws1 = wb.active
    ws1.title = "Cruce Completo"
    _escribir_hoja_cruce(ws1, df_export, _COLOR_AZUL_CLARO)
    
    # Hoja 2: Matches Dudosos
    df_dudosos = df_export[df_export["Calidad del Match"] == "Dudoso"]
    ws2 = wb.create_sheet("Matches Dudosos")
    _escribir_hoja_cruce(ws2, df_dudosos, "FFC000") # Amarillo
    
    # Hoja 3: Sin Correo (Gap de creación de la FGE)
    df_sin_correo = df_export[df_export["Tiene Correo"] == "No"][
        ["CURP", "Nombre (RRHH)", "Puesto (RRHH)", "Puesto Simplificado", "Estatus (RRHH)", "Región (RRHH)", "Área (RRHH)"]
    ]
    ws3 = wb.create_sheet("Sin Correo")
    _escribir_hoja_cruce(ws3, df_sin_correo, "C00000") # Rojo
    
    # Hoja 4: Con Correo Sin Acceso (Problema de adopción)
    df_sin_acceso = df_export[(df_export["Tiene Correo"] == "Sí") & (df_export["Ha Accedido"] == "No")][
        ["CURP", "Nombre (RRHH)", "Puesto (RRHH)", "Puesto Simplificado", "Correo Institucional", "Región (RRHH)", "Área (RRHH)"]
    ]
    ws4 = wb.create_sheet("Con Correo Sin Acceso")
    _escribir_hoja_cruce(ws4, df_sin_acceso, "ED7D31") # Naranja
    
    wb.save(ruta_salida)
    print(f"  -> Excel de cruce guardado: {ruta_salida.name}")
    return ruta_salida


def generar_excel_analisis(
    resumen: dict,
    periodos: list[tuple],
    ruta_salida: Path,
    fecha_ref
) -> Path:
    """Genera un archivo Excel con el análisis ejecutivo y tablas consolidadas formateadas."""
    wb = Workbook()
    
    # ---- Hoja 1: Resumen de Adopción ----
    ws = wb.active
    ws.title = "Resumen de Adopción"
    ws.sheet_properties.tabColor = _COLOR_AZUL_FGE
    ws.views.sheetView[0].showGridLines = True
    
    # Cabecera
    ws["A1"] = "FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN"
    ws["A1"].font = _FONT_TITLE
    ws["A2"] = "Diagnóstico de Adopción y Uso de Correos Institucionales"
    ws["A2"].font = Font(name="Arial", size=12, bold=True, color="333333")
    ws["A3"] = f"Fecha del análisis: {fecha_ref.strftime('%d/%m/%Y %H:%M')}"
    ws["A3"].font = _FONT_SUBTITLE
    
    # Título Tabla 1
    ws["A5"] = "1. INDICADORES DE COBERTURA Y ADOPCIÓN POR PUESTO"
    ws["A5"].font = Font(name="Arial", size=11, bold=True, color=_COLOR_AZUL_FGE)
    
    headers_res = [
        "Puesto de la Triada", "Universo RH", "Correos Creados", 
        "Cobertura %", "Con Acceso Activo", "Adopción / Correo %", 
        "Adopción / Universo %", "Sin Correo (Gap)", "Con Correo Sin Acceso"
    ]
    
    # Escribir Cabecera Tabla 1
    for c_idx, h in enumerate(headers_res, 1):
        cell = ws.cell(row=6, column=c_idx, value=h)
        cell.font = _FONT_HEADER
        cell.fill = _FILL_HEADER
        cell.alignment = _ALIGN_CENTER
        cell.border = _BORDER_THIN
        
    # Datos Tabla 1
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
                name,
                m["total"],
                m["con_correo"],
                m["con_correo"] / m["total"] if m["total"] else 0.0,
                m["con_acceso"],
                m["con_acceso"] / m["con_correo"] if m["con_correo"] else 0.0,
                m["con_acceso"] / m["total"] if m["total"] else 0.0,
                m["total"] - m["con_correo"],
                m["con_correo"] - m["con_acceso"]
            ]
            for c_idx, val in enumerate(vals, 1):
                cell = ws.cell(row=row_idx, column=c_idx, value=val)
                cell.font = _FONT_CELL
                cell.border = _BORDER_THIN
                if c_idx == 1:
                    cell.alignment = _ALIGN_LEFT
                else:
                    cell.alignment = _ALIGN_CENTER
                    
                # Formatear celdas (valores numéricos reales)
                if c_idx in [2, 3, 5, 8, 9]:
                    cell.number_format = '#,##0'
                elif c_idx in [4, 6, 7]:
                    cell.number_format = '0.0%'
                    
                if row_idx % 2 == 1:
                    cell.fill = _FILL_ZEBRA
            row_idx += 1
            
    # Fila de Totales Tabla 1
    m_gen = resumen["General"]
    total_vals = [
        "Total General",
        m_gen["total"],
        m_gen["con_correo"],
        m_gen["con_correo"] / m_gen["total"] if m_gen["total"] else 0.0,
        m_gen["con_acceso"],
        m_gen["con_acceso"] / m_gen["con_correo"] if m_gen["con_correo"] else 0.0,
        m_gen["con_acceso"] / m_gen["total"] if m_gen["total"] else 0.0,
        m_gen["total"] - m_gen["con_correo"],
        m_gen["con_correo"] - m_gen["con_acceso"]
    ]
    for c_idx, val in enumerate(total_vals, 1):
        cell = ws.cell(row=row_idx, column=c_idx, value=val)
        cell.font = _FONT_TOTAL
        cell.fill = _FILL_TOTAL
        cell.border = _BORDER_TOTAL
        if c_idx == 1:
            cell.alignment = _ALIGN_LEFT
        else:
            cell.alignment = _ALIGN_CENTER
            
        if c_idx in [2, 3, 5, 8, 9]:
            cell.number_format = '#,##0'
        elif c_idx in [4, 6, 7]:
            cell.number_format = '0.0%'
            
    # Título Tabla 2
    start_row_t2 = row_idx + 3
    ws.cell(row=start_row_t2, column=1, value="2. FRECUENCIA DE ACCESO (EMPLEADOS QUE SÍ ACCEDIERON)").font = Font(
        name="Arial", size=11, bold=True, color=_COLOR_AZUL_FGE
    )
    
    headers_t2 = ["Puesto de la Triada", "Con Acceso Activo", "Última semana", "Último mes", "Últimos 6 meses", "Último año", "Más de un año"]
    header_row_t2 = start_row_t2 + 1
    
    # Escribir Cabecera Tabla 2
    for c_idx, h in enumerate(headers_t2, 1):
        cell = ws.cell(row=header_row_t2, column=c_idx, value=h)
        cell.font = _FONT_HEADER
        cell.fill = _FILL_HEADER
        cell.alignment = _ALIGN_CENTER
        cell.border = _BORDER_THIN
        
    # Datos Tabla 2
    row_idx_t2 = header_row_t2 + 1
    for key, name in roles_names.items():
        if key in resumen:
            m = resumen[key]
            vals = [
                name,
                m["con_acceso"]
            ] + [m["desglose_temporal"].get(p[0], 0) for p in periodos]
            
            for c_idx, val in enumerate(vals, 1):
                cell = ws.cell(row=row_idx_t2, column=c_idx, value=val)
                cell.font = _FONT_CELL
                cell.border = _BORDER_THIN
                if c_idx == 1:
                    cell.alignment = _ALIGN_LEFT
                else:
                    cell.alignment = _ALIGN_CENTER
                if c_idx >= 2:
                    cell.number_format = '#,##0'
                if row_idx_t2 % 2 == 1:
                    cell.fill = _FILL_ZEBRA
            row_idx_t2 += 1
            
    # Fila de Totales Tabla 2
    total_vals_t2 = [
        "Total General",
        m_gen["con_acceso"]
    ] + [m_gen["desglose_temporal"].get(p[0], 0) for p in periodos]
    
    for c_idx, val in enumerate(total_vals_t2, 1):
        cell = ws.cell(row=row_idx_t2, column=c_idx, value=val)
        cell.font = _FONT_TOTAL
        cell.fill = _FILL_TOTAL
        cell.border = _BORDER_TOTAL
        if c_idx == 1:
            cell.alignment = _ALIGN_LEFT
        else:
            cell.alignment = _ALIGN_CENTER
        if c_idx >= 2:
            cell.number_format = '#,##0'
            
    # Autoajustar anchos de columnas
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max_len + 4, 45)
        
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
    _escribir_hoja_cruce(ws, df_export, "FFC000")
    wb.save(ruta_salida)
    print(f"  -> Archivo de dudosos guardado: {ruta_salida.name}")
    return ruta_salida
