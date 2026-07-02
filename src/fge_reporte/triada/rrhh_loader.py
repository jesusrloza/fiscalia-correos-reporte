"""Carga del archivo de RRHH."""
import pandas as pd
from pathlib import Path

from src.fge_reporte.common.gw_loader import detectar_archivos_gw_rrhh


def cargar_rrhh(inputs_dir: Path, archivo: str | None, header_row: int) -> pd.DataFrame:
    if archivo:
        ruta = inputs_dir / archivo
    else:
        ruta, _ = detectar_archivos_gw_rrhh(inputs_dir)
    print(f"  -> RRHH: {ruta.name}")

    df = pd.read_excel(ruta, header=header_row, engine="openpyxl")
    df.columns = [str(c).strip() for c in df.columns]
    return df.dropna(how="all").reset_index(drop=True)
