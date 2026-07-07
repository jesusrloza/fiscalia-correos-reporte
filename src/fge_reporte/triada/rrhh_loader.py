"""Carga del archivo de RRHH."""
import pandas as pd
from pathlib import Path

from src.fge_reporte.common.gw_loader import detectar_archivo_rrhh_personal


def cargar_rrhh(inputs_dir: Path, archivo: str | None, header_row: int) -> pd.DataFrame:
    ruta = detectar_archivo_rrhh_personal(inputs_dir, archivo)
    print(f"  -> RRHH: {ruta.name}")

    df = pd.read_excel(ruta, header=header_row, engine="openpyxl")
    df.columns = [str(c).strip() for c in df.columns]
    return df.dropna(how="all").reset_index(drop=True)
