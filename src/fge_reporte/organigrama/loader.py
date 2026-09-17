"""Carga del catálogo de organigrama v5 (insumo Drive)."""
from pathlib import Path

import pandas as pd

from config import INPUTS_DIR, ORGANIGRAMA_NIVEL
from src.fge_reporte.common.gw_loader import detectar_archivo_organigrama
from src.fge_reporte.organigrama.hierarchy import enriquecer_unidades, es_unidad_valida

_COLUMNAS = {
    "id": "id_organigrama",
    "unidad responsable": "unidad_responsable",
    "unidad ejecutora": "unidad_ejecutora",
    "unidad informante": "unidad_informante",
    "unidad final": "unidad_final",
    "region": "region",
    "nombre(s)": "nombre",
    "nombre": "nombre",
    "ap. paterno": "apellido_paterno",
    "apellido paterno": "apellido_paterno",
    "ap. materno": "apellido_materno",
    "apellido materno": "apellido_materno",
    "nivel renglon": "nivel_renglon",
    "correos verificados en google": "correos_raw",
    "correos verificados": "correos_raw",
    "propuestas": "propuestas",
    "origen": "origen",
}

_ACENTOS = str.maketrans({
    "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u", "ñ": "n",
})


def _normalizar_encabezado(col) -> str:
    return str(col).strip().lower().replace("_", " ").translate(_ACENTOS)


def detectar_header_row(ruta: Path, max_filas: int = 8) -> int:
    """Fila (0-index) donde están los encabezados v5."""
    raw = pd.read_excel(ruta, header=None, nrows=max_filas, engine="openpyxl")
    for i, row in raw.iterrows():
        flat = " ".join(_normalizar_encabezado(c) for c in row if pd.notna(c))
        if "unidad responsable" in flat and "correos verificados" in flat:
            return int(i)
    return 0


def _mapear_columnas(df: pd.DataFrame) -> pd.DataFrame:
    rename = {}
    for col in df.columns:
        clave = _normalizar_encabezado(col)
        if clave in _COLUMNAS:
            rename[col] = _COLUMNAS[clave]
    if "unidad_responsable" not in rename.values():
        raise ValueError(f"No se reconocieron columnas de organigrama v5: {list(df.columns)}")
    return df.rename(columns=rename)


def _limpiar_texto(valor):
    if pd.isna(valor) or str(valor).strip().lower() in ("nan", "none", ""):
        return None
    return str(valor).strip()


def _limpiar_correos(valor) -> str:
    if pd.isna(valor) or str(valor).strip().lower() in ("nan", "none", ""):
        return ""
    return str(valor).strip()


def _inferir_nivel_renglon(row) -> str:
    if "nivel_renglon" in row.index and pd.notna(row.get("nivel_renglon")):
        actual = str(row["nivel_renglon"]).strip().upper()
        if actual and actual.lower() not in ("nan", "none"):
            return actual
    if es_unidad_valida(row.get("unidad_final")):
        return "UF"
    if es_unidad_valida(row.get("unidad_informante")):
        return "UI"
    if es_unidad_valida(row.get("unidad_ejecutora")):
        return "UE"
    return "UR"


def cargar_organigrama(
    inputs_dir: Path | None = None,
    archivo: str | None = None,
    header_row: int | None = None,
    nivel: str | None = None,
    ruta: Path | None = None,
) -> pd.DataFrame:
    if ruta is None:
        inputs_dir = inputs_dir or INPUTS_DIR
        ruta = detectar_archivo_organigrama(inputs_dir, archivo)
    print(f"  -> Organigrama: {ruta.name}")

    if header_row is None:
        header_row = detectar_header_row(ruta)

    df = pd.read_excel(ruta, header=header_row, engine="openpyxl")
    df = _mapear_columnas(df)
    df = df.dropna(how="all").reset_index(drop=True)

    for col in (
        "unidad_responsable", "unidad_ejecutora", "unidad_informante",
        "unidad_final", "nombre", "apellido_paterno", "apellido_materno",
        "region", "origen", "id_organigrama",
    ):
        if col not in df.columns:
            df[col] = None
        df[col] = df[col].apply(_limpiar_texto)

    if "correos_raw" not in df.columns:
        df["correos_raw"] = ""
    else:
        df["correos_raw"] = df["correos_raw"].apply(_limpiar_correos)
    if "propuestas" not in df.columns:
        df["propuestas"] = ""
    else:
        df["propuestas"] = df["propuestas"].apply(_limpiar_correos)

    if "nivel_renglon" not in df.columns:
        df["nivel_renglon"] = None
    else:
        df["nivel_renglon"] = df["nivel_renglon"].apply(
            lambda x: str(x).strip().upper() if pd.notna(x) and str(x).strip().lower() not in ("nan", "none", "") else None
        )

    df = enriquecer_unidades(df, nivel=nivel or ORGANIGRAMA_NIVEL)
    df["nivel_renglon"] = df.apply(_inferir_nivel_renglon, axis=1)
    df["id_renglon"] = range(len(df))
    df["fila_excel"] = df["id_renglon"] + header_row + 2
    return df
