"""Reporte Excel de infractores de políticas."""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook

from src.fge_reporte.common.excel_theme import COLOR_AZUL_FGE, FONT_TITLE, escribir_df


def generar_excel_infractores(
    df: pd.DataFrame,
    reglas: list[dict],
    ruta_salida: Path,
) -> Path:
    wb = Workbook()

    ws1 = wb.active
    ws1.title = "Infractores"
    export = df.rename(columns={
        "regla_id": "Regla",
        "descripcion": "Descripción",
        "severidad": "Severidad",
        "persona": "Persona",
        "identificador": "Identificador",
        "unidad": "Unidad",
        "correos": "Correo(s)",
        "evidencia": "Evidencia",
    })
    if export.empty:
        export = pd.DataFrame(columns=[
            "Regla", "Descripción", "Severidad", "Persona", "Identificador",
            "Unidad", "Correo(s)", "Evidencia",
        ])
    escribir_df(ws1, export, "C00000")

    ws2 = wb.create_sheet("Resumen por regla")
    if not df.empty:
        resumen = df.groupby(["regla_id", "descripcion", "severidad"]).size().reset_index(name="conteo")
        resumen = resumen.rename(columns={
            "regla_id": "Regla", "descripcion": "Descripción", "severidad": "Severidad", "conteo": "Infracciones",
        })
    else:
        resumen = pd.DataFrame(columns=["Regla", "Descripción", "Severidad", "Infracciones"])
    escribir_df(ws2, resumen, COLOR_AZUL_FGE)

    ws3 = wb.create_sheet("Config activa")
    ws3["A1"] = "Reglas vigentes"
    ws3["A1"].font = FONT_TITLE
    cfg = pd.DataFrame(reglas)
    if not cfg.empty:
        escribir_df(ws3, cfg, tab_color="70AD47", max_width=60)
    else:
        escribir_df(ws3, pd.DataFrame(columns=["id", "descripcion", "activa", "severidad"]))

    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ruta_salida)
    print(f"  -> Excel infractores: {ruta_salida.name} ({len(df)} infracciones)")
    return ruta_salida
