"""Carga del consolidado de organigrama."""
import pandas as pd
from pathlib import Path

from config import OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR, ORGANIGRAMA_NIVEL
from src.fge_reporte.common.gw_loader import detectar_archivo_organigrama
from src.fge_reporte.organigrama.hierarchy import enriquecer_unidades, es_unidad_valida

_COLUMNAS_V4 = {
    "unidad responsable": "unidad_responsable",
    "unidad ejecutora": "unidad_ejecutora",
    "unidad informante": "unidad_informante",
    "unidad final": "unidad_final",
    "nombre(s)": "nombre",
    "nombre": "nombre",
    "ap. paterno": "apellido_paterno",
    "apellido paterno": "apellido_paterno",
    "ap. materno": "apellido_materno",
    "apellido materno": "apellido_materno",
    "nivel renglón": "nivel_renglon",
    "nivel renglon": "nivel_renglon",
    "correos verificados en google": "correos_raw",
    "correos verificados": "correos_raw",
}


def _normalizar_encabezado(col) -> str:
    return str(col).strip().lower().replace("_", " ")


def _mapear_columnas(df: pd.DataFrame) -> pd.DataFrame:
    rename = {}
    for col in df.columns:
        clave = _normalizar_encabezado(col)
        if clave in _COLUMNAS_V4:
            rename[col] = _COLUMNAS_V4[clave]
    if not rename:
        raise ValueError(f"No se reconocieron columnas de organigrama: {list(df.columns)}")
    return df.rename(columns=rename)


def _limpiar_texto(valor):
    if pd.isna(valor) or str(valor).strip().lower() in ("nan", "none", ""):
        return None
    return str(valor).strip()


def _inferir_nivel_renglon(row) -> str:
    if "nivel_renglon" in row.index and pd.notna(row.get("nivel_renglon")):
        return str(row["nivel_renglon"]).strip().upper()
    if es_unidad_valida(row.get("unidad_final")):
        return "UF"
    return "UI"


def cargar_organigrama(
    inputs_dir: Path,
    archivo: str | None,
    header_row: int,
    nivel: str | None = None,
) -> pd.DataFrame:
    ruta = detectar_archivo_organigrama(inputs_dir, archivo, OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR)
    print(f"  -> Organigrama: {ruta.name}")

    df = pd.read_excel(ruta, header=header_row, engine="openpyxl")
    df = _mapear_columnas(df)
    df = df.dropna(how="all").reset_index(drop=True)

    columnas_texto = (
        "unidad_responsable", "unidad_ejecutora", "unidad_informante",
        "unidad_final", "nombre", "apellido_paterno", "apellido_materno", "correos_raw",
    )
    for col in columnas_texto:
        if col not in df.columns:
            df[col] = None
        if col == "correos_raw":
            df[col] = df[col].apply(lambda x: str(x).strip() if pd.notna(x) and str(x).strip().lower() != "nan" else "")
        else:
            df[col] = df[col].apply(_limpiar_texto)

    if "nivel_renglon" not in df.columns:
        df["nivel_renglon"] = None
    else:
        df["nivel_renglon"] = df["nivel_renglon"].apply(
            lambda x: str(x).strip().upper() if pd.notna(x) and str(x).strip().lower() not in ("nan", "none", "") else None
        )

    df = enriquecer_unidades(df, nivel=nivel or ORGANIGRAMA_NIVEL)
    df["nivel_renglon"] = df.apply(_inferir_nivel_renglon, axis=1)
    df["id_renglon"] = range(len(df))
    return df
