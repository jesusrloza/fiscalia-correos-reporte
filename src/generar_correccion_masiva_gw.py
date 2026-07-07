"""Genera CSV de corrección masiva (OU/Department) para Google Admin."""
import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    INPUTS_DIR,
    NOMBRE_EXCEL_SIN_CORREO_AREA,
    OUTPUTS_ESTRUCTURA_DIR,
    OUTPUTS_ORGANIGRAMA_DIR,
    USER_DOWNLOAD_FILE,
    nombre_csv_correccion_masiva_gw,
)
from src.fge_reporte.common.gw_loader import cargar_user_download, preparar_nombres_user_download
from src.fge_reporte.estructura.analyzer import inferir_org_unit_path

COLUMNAS_CORRECCION = [
    "Email Address [Required]",
    "Org Unit Path [Required]",
    "Department",
]


def _filas_correccion_organigrama(ruta: Path, df_gw: pd.DataFrame) -> list[dict]:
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
    return filas


def _filas_correccion_gw_generico(df_gw: pd.DataFrame, ou_default: str) -> list[dict]:
    """Cuentas con OU genérica u oficina del fiscal."""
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
    return filas


def main():
    parser = argparse.ArgumentParser(description="Genera CSV de corrección masiva Google Admin")
    parser.add_argument(
        "--origen",
        choices=("organigrama", "gw_generico"),
        default="organigrama",
        help="Fuente de filas a corregir",
    )
    parser.add_argument("--input", default=None, help="Excel sin_correo_area (organigrama)")
    parser.add_argument("--salida", default=None)
    args = parser.parse_args()

    print("=" * 60)
    print(f"  Generación CSV corrección masiva GW ({args.origen})")
    print("=" * 60)

    df_gw = preparar_nombres_user_download(cargar_user_download(INPUTS_DIR, USER_DOWNLOAD_FILE))

    if args.origen == "organigrama":
        ruta = Path(args.input) if args.input else OUTPUTS_ORGANIGRAMA_DIR / NOMBRE_EXCEL_SIN_CORREO_AREA
        if not ruta.exists():
            raise FileNotFoundError(f"No se encontró {ruta}. Ejecute reporte_organigrama.py primero.")
        filas = _filas_correccion_organigrama(ruta, df_gw)
        out_dir = OUTPUTS_ORGANIGRAMA_DIR
    else:
        from config import ORG_UNIT_PATH_DEFAULT
        filas = _filas_correccion_gw_generico(df_gw, ORG_UNIT_PATH_DEFAULT)
        out_dir = OUTPUTS_ESTRUCTURA_DIR

    ruta_csv = Path(args.salida) if args.salida else out_dir / nombre_csv_correccion_masiva_gw(datetime.now())
    out = pd.DataFrame(filas, columns=COLUMNAS_CORRECCION) if filas else pd.DataFrame(columns=COLUMNAS_CORRECCION)
    ruta_csv.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(ruta_csv, index=False, encoding="utf-8-sig")
    print(f"  -> CSV corrección: {ruta_csv.name} ({len(out)} filas)")


if __name__ == "__main__":
    main()
