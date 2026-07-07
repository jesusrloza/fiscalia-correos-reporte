"""Reportes Excel del organigrama."""
import pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font

from src.fge_reporte.common.excel_theme import (
    COLOR_AZUL_FGE,
    FONT_CELL,
    FONT_HEADER,
    FONT_TITLE,
    FILL_HEADER,
    escribir_df,
)
from src.fge_reporte.organigrama.hierarchy import etiqueta_ambito_nivel
from src.fge_reporte.organigrama.brechas import enriquecer_sin_correo_area


def generar_excel_clasificados(
    df_por_unidad: pd.DataFrame,
    df_por_correo: pd.DataFrame,
    ruta_salida: Path,
) -> Path:
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "PorUnidad"
    escribir_df(ws1, df_por_unidad)

    ws2 = wb.create_sheet("PorCorreo")
    escribir_df(ws2, df_por_correo)

    dudosos = df_por_correo[df_por_correo["clasificacion"] == "dudoso"]
    ws3 = wb.create_sheet("Dudosos")
    escribir_df(ws3, dudosos if not dudosos.empty else pd.DataFrame(columns=df_por_correo.columns), "FFC000")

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
    escribir_df(ws, export[cols].rename(columns={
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
    ws["A1"].font = FONT_TITLE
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
        ws.cell(row=12, column=i, value=h).font = FONT_HEADER
        ws.cell(row=12, column=i).fill = FILL_HEADER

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
            cell.font = FONT_CELL
            if c in (4, 6):
                cell.number_format = "0.0%"
        row += 1

    wb.save(ruta_salida)
    print(f"  -> Excel análisis organigrama: {ruta_salida.name}")
    return ruta_salida


def generar_excel_brechas(
    df: pd.DataFrame,
    ruta_sin_area: Path,
    ruta_sin_acceso: Path,
    df_gw: pd.DataFrame | None = None,
):
    sin_area_base = df[~df["tiene_correo_area"] | df["solo_nominal"]][[
        "unidad_responsable", "unidad_efectiva", "nivel", "correos_raw", "correos_nominal", "nombres_nominales"
    ]]
    if df_gw is not None and not sin_area_base.empty:
        sin_area = enriquecer_sin_correo_area(sin_area_base, df_gw)
    else:
        sin_area = sin_area_base

    cols_sin = {
        "unidad_responsable": "Unidad Responsable",
        "unidad_efectiva": "Unidad Efectiva",
        "nivel": "Nivel",
        "correos_raw": "Correos en consolidado",
        "correos_nominal": "Correos nominales detectados",
        "nombres_nominales": "Nombres en Google Workspace",
        "correo_propuesto": "Correo propuesto",
        "org_unit_path_sugerido": "Org Unit Path sugerido",
        "titular_rrhh": "Titular RRHH",
        "accion_sugerida": "Acción sugerida",
        "estado_gw": "Estado GW",
    }
    export_sin = sin_area.rename(columns={k: v for k, v in cols_sin.items() if k in sin_area.columns})
    export_sin = export_sin[[c for c in cols_sin.values() if c in export_sin.columns]]

    wb1 = Workbook()
    ws1 = wb1.active
    ws1.title = "Sin Correo de Área"
    escribir_df(ws1, export_sin, "C00000")
    wb1.save(ruta_sin_area)

    cols_acceso = ["unidad_responsable", "unidad_efectiva", "correo_area_referencia", "nivel"]
    if "last_sign_in" in df.columns:
        cols_acceso.append("last_sign_in")
    sin_acceso = df[df["tiene_correo_area"] & df["en_gw"] & ~df["ha_accedido"]][cols_acceso]
    rename_acceso = {
        "unidad_responsable": "Unidad Responsable",
        "unidad_efectiva": "Unidad Efectiva",
        "correo_area_referencia": "Correo de Área",
        "nivel": "Nivel",
        "last_sign_in": "Último acceso GW",
    }
    wb2 = Workbook()
    ws2 = wb2.active
    ws2.title = "Correo Área Sin Acceso"
    escribir_df(ws2, sin_acceso.rename(columns=rename_acceso), "ED7D31")
    wb2.save(ruta_sin_acceso)
    print(f"  -> Excel brechas: {ruta_sin_area.name}, {ruta_sin_acceso.name}")
