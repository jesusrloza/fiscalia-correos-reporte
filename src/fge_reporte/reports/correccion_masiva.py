"""Generación CSV corrección masiva Google Admin."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from config import ORG_UNIT_PATH_DEFAULT, OUTPUTS_ORGANIGRAMA_DIR, NOMBRE_EXCEL_SIN_CORREO_AREA
from src.fge_reporte.estructura.analyzer import inferir_org_unit_path

COLUMNAS_CORRECCION = [
    "Email Address [Required]",
    "Org Unit Path [Required]",
    "Department",
]


def generar_organigrama(ruta_salida: Path, df_gw: pd.DataFrame, ruta_input: Path | None = None) -> Path:
    ruta = ruta_input or (OUTPUTS_ORGANIGRAMA_DIR / NOMBRE_EXCEL_SIN_CORREO_AREA)
    df = pd.read_excel(ruta, sheet_name="Sin Correo de Área", engine="openpyxl")
    filas = []
    for _, row in df.iterrows():
        accion = str(row.get("Acción sugerida", "")).lower()
        if accion != "corregir_ou":
            continue
        emails = str(row.get("Correos nominales detectados", "")).split(";")
        ou = row.get("Org Unit Path sugerido") or inferir_org_unit_path(
            df_gw, str(row.get("Unidad Efectiva", ""))
        )
        if not ou:
            continue
        dept = str(row.get("Unidad Efectiva", ""))[:200]
        for email in emails:
            email = email.strip().lower()
            if email and "@" in email:
                filas.append({
                    "Email Address [Required]": email,
                    "Org Unit Path [Required]": str(ou).strip(),
                    "Department": dept,
                })
    pd.DataFrame(filas, columns=COLUMNAS_CORRECCION).to_csv(ruta_salida, index=False, encoding="utf-8-sig")
    return ruta_salida


def generar_generico(ruta_salida: Path, df_gw: pd.DataFrame, ou_default: str | None = None) -> Path:
    ou_default = ou_default or ORG_UNIT_PATH_DEFAULT
    filas = []
    genericas = ("oficina del fiscal", "fiscalía general", "fiscalia general", "sin asignar")
    for _, row in df_gw.iterrows():
        org = str(row.get("org_unit_path", "") or "").lower()
        dept = str(row.get("department", "") or "").lower()
        if any(g in org or g in dept for g in genericas):
            unidad = row.get("department") or dept
            ou_sug = inferir_org_unit_path(df_gw, str(unidad)) or ou_default
            filas.append({
                "Email Address [Required]": row["email"],
                "Org Unit Path [Required]": str(ou_sug).strip(),
                "Department": str(row.get("department", ""))[:200],
            })
    pd.DataFrame(filas, columns=COLUMNAS_CORRECCION).to_csv(ruta_salida, index=False, encoding="utf-8-sig")
    return ruta_salida
