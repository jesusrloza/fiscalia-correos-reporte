"""Carga del consolidado de organigrama."""
import pandas as pd
from pathlib import Path

from src.fge_reporte.common.gw_loader import detectar_archivo_organigrama
from src.fge_reporte.organigrama.hierarchy import enriquecer_unidades


def cargar_organigrama(inputs_dir: Path, archivo: str | None, header_row: int) -> pd.DataFrame:
    ruta = detectar_archivo_organigrama(inputs_dir, archivo)
    print(f"  -> Organigrama: {ruta.name}")

    df = pd.read_excel(ruta, header=header_row, engine="openpyxl")
    df.columns = ["unidad_responsable", "unidad_ejecutora", "unidad_informante", "correos_raw"]
    df = df.dropna(how="all").reset_index(drop=True)

    for col in ("unidad_responsable", "unidad_ejecutora", "unidad_informante"):
        df[col] = df[col].apply(lambda x: str(x).strip() if pd.notna(x) and str(x).strip().lower() != "nan" else None)

    df = enriquecer_unidades(df)
    df["id_renglon"] = range(len(df))
    return df
