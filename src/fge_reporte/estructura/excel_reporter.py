"""Reportes Excel del pipeline de estructura RRHH."""
import pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font

from src.fge_reporte.common.excel_theme import COLOR_AZUL_FGE, FONT_HEADER, escribir_df as _escribir_df

_COLS_EXPORT = {
    "centro": "Centro",
    "adscripcion": "Adscripción",
    "localidad": "Localidad",
    "puesto": "Puesto",
    "puesto_canonico": "Puesto canónico",
    "categoria": "Categoría",
    "nombre_completo": "Titular",
    "curp": "CURP",
    "vacante": "Vacante",
    "correo_propuesto": "Correo propuesto",
    "correos_organigrama": "Correos organigrama",
    "crosswalk_estado": "Estado del cruce",
    "crosswalk_score": "Similitud del cruce",
    "unidad_organigrama": "Unidad organigrama",
    "clasificacion_propuesta": "Clasificación",
    "en_gw": "En Google",
    "correo_gw_referencia": "Correo GW referencia",
    "correos_area_gw": "Correos área en GW",
    "org_unit_path_sugerido": "Org Unit Path sugerido",
    "estado": "Estado",
}


def _export_cols(df: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in _COLS_EXPORT if c in df.columns]
    out = df[cols].copy()
    if "en_gw" in out.columns:
        out["en_gw"] = out["en_gw"].map({True: "Sí", False: "No"})
    if "vacante" in out.columns:
        out["vacante"] = out["vacante"].map({True: "Sí", False: "No"})
    if "crosswalk_estado" in out.columns:
        out["crosswalk_estado"] = out["crosswalk_estado"].map(
            {"exacto": "exacto", "fuzzy": "aproximado", "sin_match": "sin_cruce"}
        ).fillna(out["crosswalk_estado"])
    return out.rename(columns=_COLS_EXPORT)


def generar_excel_pendientes(
    df: pd.DataFrame,
    resumen: dict,
    df_por_puesto: pd.DataFrame,
    df_por_adscripcion: pd.DataFrame,
    df_config: pd.DataFrame,
    ruta_salida: Path,
) -> Path:
    wb = Workbook()

    hojas = [
        ("Pendientes", df[df["estado"] == "pendiente_crear"], "C00000"),
        ("Sin propuesta", df[df["estado"] == "sin_propuesta"], "FFC000"),
    ]

    first = True
    for titulo, subset, color in hojas:
        ws = wb.active if first else wb.create_sheet(titulo)
        if first:
            ws.title = titulo
            first = False
        _escribir_df(ws, _export_cols(subset), color)

    ws_res = wb.create_sheet("Resumen")
    ws_res.sheet_properties.tabColor = COLOR_AZUL_FGE
    ws_res["A1"] = "Reporte de correos de área pendientes — ESTRUCTURA RRHH"
    ws_res["A1"].font = Font(name="Arial", size=14, bold=True, color=COLOR_AZUL_FGE)
    fila = 3
    for k, v in resumen.items():
        ws_res.cell(row=fila, column=1, value=k)
        ws_res.cell(row=fila, column=2, value=v)
        fila += 1
    fila += 1
    ws_res.cell(row=fila, column=1, value="Por puesto").font = Font(bold=True)
    fila += 1
    if not df_por_puesto.empty:
        for col_idx, col in enumerate(df_por_puesto.columns, 1):
            ws_res.cell(row=fila, column=col_idx, value=col).font = FONT_HEADER
        fila += 1
        for _, row in df_por_puesto.iterrows():
            for col_idx, val in enumerate(row, 1):
                ws_res.cell(row=fila, column=col_idx, value=val)
            fila += 1

    ws_cfg = wb.create_sheet("Config puestos")
    _escribir_df(ws_cfg, df_config, "5B9BD5")

    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ruta_salida)
    print(f"  -> Excel pendientes: {ruta_salida.name}")
    return ruta_salida


def generar_excel_cruce(df: pd.DataFrame, ruta_salida: Path) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Cruce completo"
    _escribir_df(ws, _export_cols(df))
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ruta_salida)
    print(f"  -> Excel cruce estructura: {ruta_salida.name}")
    return ruta_salida
