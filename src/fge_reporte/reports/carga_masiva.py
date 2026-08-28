"""Generación CSV carga masiva Google Admin."""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

from config import (
    INPUTS_DIR,
    ORG_UNIT_PATH_DEFAULT,
    PASSWORD_TEMPORAL_DEFAULT,
)
from src.fge_reporte.estructura.analyzer import inferir_org_unit_path


COLUMNAS_GW = [
    "First Name [Required]",
    "Last Name [Required]",
    "Email Address [Required]",
    "Password [Required]",
    "Org Unit Path [Required]",
    "Department",
    "Employee Title",
    "Change Password at Next Sign-In",
]


def _password(valor: str | None, aleatoria: bool = False) -> str:
    if aleatoria:
        return str(random.randint(10000, 99999))
    return valor or PASSWORD_TEMPORAL_DEFAULT


def _fila_gw(row, df_gw, email: str, puesto=None) -> dict:
    nombres = str(row.get("Titular", row.get("titular", ""))).split()
    first = nombres[0] if nombres else "Cuenta"
    last = " ".join(nombres[1:]) if len(nombres) > 1 else "Area"
    adscripcion = str(row.get("Adscripción", row.get("Centro", "")))
    org_path = row.get("Org Unit Path sugerido") or inferir_org_unit_path(df_gw, adscripcion)
    org_path = org_path or ORG_UNIT_PATH_DEFAULT
    return {
        "First Name [Required]": first[:50],
        "Last Name [Required]": last[:50],
        "Email Address [Required]": email,
        "Password [Required]": _password(None),
        "Org Unit Path [Required]": str(org_path).strip(),
        "Department": str(row.get("Centro", adscripcion))[:200],
        "Employee Title": str(puesto or row.get("Puesto canónico", row.get("Centro", "")))[:200],
        "Change Password at Next Sign-In": "True",
    }


def generar_desde_estructura(ruta_salida: Path, df_gw: pd.DataFrame, ruta_pendientes: Path | None = None) -> Path:
    from config import OUTPUTS_ESTRUCTURA_DIR, NOMBRE_EXCEL_CORREOS_AREA_PENDIENTES

    ruta_excel = ruta_pendientes or (OUTPUTS_ESTRUCTURA_DIR / NOMBRE_EXCEL_CORREOS_AREA_PENDIENTES)
    df = pd.read_excel(ruta_excel, sheet_name="Pendientes", engine="openpyxl")
    col_estado = "Estado del cruce" if "Estado del cruce" in df.columns else "Estado crosswalk"
    if col_estado in df.columns:
        df = df[df[col_estado].isin(["exacto", "aproximado", "fuzzy"])]
    filas = []
    for _, row in df.iterrows():
        email = row.get("Correo propuesto")
        if pd.isna(email) or not str(email).strip():
            continue
        if row.get("Vacante") == "Sí":
            continue
        filas.append(_fila_gw(row, df_gw, str(email).strip().lower()))
    pd.DataFrame(filas, columns=COLUMNAS_GW).to_csv(ruta_salida, index=False, encoding="utf-8-sig")
    return ruta_salida


def generar_desde_organigrama(ruta_salida: Path, df_gw: pd.DataFrame, ruta_sin_correo: Path | None = None) -> Path:
    from config import OUTPUTS_ORGANIGRAMA_DIR, NOMBRE_EXCEL_SIN_CORREO_AREA

    ruta_excel = ruta_sin_correo or (OUTPUTS_ORGANIGRAMA_DIR / NOMBRE_EXCEL_SIN_CORREO_AREA)
    df = pd.read_excel(ruta_excel, sheet_name="Sin Correo de Área", engine="openpyxl")
    filas = []
    for _, row in df.iterrows():
        email = row.get("Correo propuesto")
        if pd.isna(email) or not str(email).strip():
            continue
        accion = str(row.get("Acción sugerida", "")).lower()
        if accion and accion != "crear":
            continue
        pseudo = {
            "Titular": row.get("Titular RRHH") or row.get("Nombres en Google Workspace") or "Cuenta Area",
            "Centro": row.get("Unidad Efectiva", "Cuenta"),
            "Adscripción": row.get("Unidad Responsable", ""),
            "Org Unit Path sugerido": row.get("Org Unit Path sugerido"),
        }
        filas.append(_fila_gw(pseudo, df_gw, str(email).strip().lower(), puesto=row.get("Unidad Efectiva")))
    pd.DataFrame(filas, columns=COLUMNAS_GW).to_csv(ruta_salida, index=False, encoding="utf-8-sig")
    return ruta_salida
