"""Genera CSV de carga masiva para Google Admin."""
import argparse
import random
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    INPUTS_DIR,
    NOMBRE_EXCEL_CORREOS_AREA_PENDIENTES,
    NOMBRE_EXCEL_SIN_CORREO_AREA,
    ORG_UNIT_PATH_DEFAULT,
    OUTPUTS_ESTRUCTURA_DIR,
    OUTPUTS_ORGANIGRAMA_DIR,
    PASSWORD_TEMPORAL_DEFAULT,
    USER_DOWNLOAD_FILE,
    nombre_csv_carga_masiva_gw,
)
from src.fge_reporte.common.gw_loader import cargar_user_download, preparar_nombres_user_download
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


def _password(valor: str | None, aleatoria: bool) -> str:
    if aleatoria:
        return str(random.randint(10000, 99999))
    return valor or PASSWORD_TEMPORAL_DEFAULT


def _filas_desde_estructura(ruta_excel: Path, df_gw: pd.DataFrame, excluir_revision_manual: bool) -> list[dict]:
    df = pd.read_excel(ruta_excel, sheet_name="Pendientes", engine="openpyxl")
    if excluir_revision_manual and not df.empty and "Estado crosswalk" in df.columns:
        df = df[df["Estado crosswalk"].isin(["exacto", "fuzzy"])]
    filas = []
    for _, row in df.iterrows():
        email = row.get("Correo propuesto")
        if pd.isna(email) or not str(email).strip():
            continue
        if row.get("Vacante") == "Sí":
            continue
        filas.append(_fila_gw(row, df_gw, str(email).strip().lower()))
    return filas


def _filas_desde_organigrama(ruta_excel: Path, df_gw: pd.DataFrame) -> list[dict]:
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
    return filas


def _fila_gw(row, df_gw, email: str, puesto=None) -> dict:
    nombres = str(row.get("Titular", "")).split()
    if len(nombres) >= 3:
        last_name = f"{nombres[0]} {nombres[1]}"
        first_name = " ".join(nombres[2:])
    elif len(nombres) == 2:
        last_name, first_name = nombres[0], nombres[1]
    else:
        centro = str(row.get("Centro", "Cuenta"))
        first_name = centro.split()[0] if centro else "Cuenta"
        last_name = "Area"

    org_path = row.get("Org Unit Path sugerido")
    adscripcion = str(row.get("Adscripción", row.get("Centro", "")))
    if (pd.isna(org_path) or not str(org_path).strip()) and df_gw is not None:
        org_path = inferir_org_unit_path(df_gw, adscripcion)
    if pd.isna(org_path) or not str(org_path).strip():
        org_path = ORG_UNIT_PATH_DEFAULT

    return {
        "First Name [Required]": first_name,
        "Last Name [Required]": last_name,
        "Email Address [Required]": email,
        "Password [Required]": _password(None, False),
        "Org Unit Path [Required]": str(org_path).strip(),
        "Department": str(row.get("Centro", puesto or ""))[:200],
        "Employee Title": str(puesto or row.get("Puesto", ""))[:200],
        "Change Password at Next Sign-In": "True",
    }


def generar_csv(
    filas: list[dict],
    ruta_salida: Path,
    password: str | None = None,
    password_aleatoria: bool = False,
) -> Path:
    if password or password_aleatoria:
        for f in filas:
            f["Password [Required]"] = _password(password, password_aleatoria)

    out = pd.DataFrame(filas, columns=COLUMNAS_GW) if filas else pd.DataFrame(columns=COLUMNAS_GW)
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(ruta_salida, index=False, encoding="utf-8-sig")
    print(f"  -> CSV carga masiva: {ruta_salida.name} ({len(out)} filas)")
    return ruta_salida


def main():
    parser = argparse.ArgumentParser(description="Genera CSV de carga masiva Google Admin")
    parser.add_argument(
        "--origen",
        choices=("estructura", "organigrama"),
        default="estructura",
        help="Fuente del Excel de pendientes (default: estructura)",
    )
    parser.add_argument("--input", default=None, help="Excel de pendientes (override)")
    parser.add_argument("--salida", default=None, help="Ruta del CSV de salida")
    parser.add_argument("--password", default=None)
    parser.add_argument("--password-aleatoria", action="store_true")
    parser.add_argument("--incluir-revision-manual", action="store_true")
    args = parser.parse_args()

    if args.input:
        ruta_excel = Path(args.input)
    elif args.origen == "organigrama":
        ruta_excel = OUTPUTS_ORGANIGRAMA_DIR / NOMBRE_EXCEL_SIN_CORREO_AREA
    else:
        ruta_excel = OUTPUTS_ESTRUCTURA_DIR / NOMBRE_EXCEL_CORREOS_AREA_PENDIENTES

    if not ruta_excel.exists():
        raise FileNotFoundError(
            f"No se encontró: {ruta_excel}. Ejecute primero reporte_{args.origen}.py"
        )

    ruta_csv = Path(args.salida) if args.salida else (
        OUTPUTS_ESTRUCTURA_DIR if args.origen == "estructura" else OUTPUTS_ORGANIGRAMA_DIR
    ) / nombre_csv_carga_masiva_gw(datetime.now())

    print("=" * 60)
    print(f"  Generación CSV carga masiva Google Admin ({args.origen})")
    print("=" * 60)

    df_gw = preparar_nombres_user_download(cargar_user_download(INPUTS_DIR, USER_DOWNLOAD_FILE))

    if args.origen == "organigrama":
        filas = _filas_desde_organigrama(ruta_excel, df_gw)
    else:
        filas = _filas_desde_estructura(ruta_excel, df_gw, not args.incluir_revision_manual)

    generar_csv(filas, ruta_csv, password=args.password, password_aleatoria=args.password_aleatoria)


if __name__ == "__main__":
    main()
