"""Adapter personal activo RRHH v1/v2."""
from __future__ import annotations

import pandas as pd

from src.fge_reporte.common.text import normalizar_nombre

# v1: UsuariosActivos RH.xlsx — header fila 6, columna Área con breadcrumb
# v2: PERSONAL ACTIVO.xlsx — adscripción corta, columnas pueden variar

_COLUMNAS_V1 = {
    "nombre": ["nombre", "nombres"],
    "paterno": ["paterno", "ap. paterno", "ap paterno"],
    "materno": ["materno", "ap. materno", "ap materno"],
    "curp": ["curp"],
    "puesto": ["puesto"],
    "estatus": ["estatus"],
    "categoria": ["categor", "categoria"],
    "area": ["area", "área"],
    "region": ["region", "región"],
    "adscripcion": ["adscripcion", "adscripción"],
}


def _detectar_header_row(ruta, candidatos: tuple[int, ...] = (0, 1, 4, 5, 6)) -> int:
    import pandas as pd
    from pathlib import Path

    path = Path(ruta)
    for row in candidatos:
        try:
            df = pd.read_excel(path, header=row, nrows=2, engine="openpyxl")
            cols = [str(c).strip().lower() for c in df.columns]
            tiene_puesto = any("puesto" in c for c in cols)
            tiene_id = any("curp" in c for c in cols) or any("estatus" in c for c in cols)
            if tiene_puesto and tiene_id:
                return row
        except Exception:
            continue
    return 6


def _mapear_columna(columns: list[str], keys: list[str]) -> str | None:
    for col in columns:
        cl = str(col).strip().lower()
        for k in keys:
            if k in cl:
                return col
    return None


def detectar_version_personal(columnas: list[str]) -> str:
    cols_lower = [str(c).strip().lower() for c in columnas]
    if any(c == "adscripción" or c == "adscripcion" for c in cols_lower):
        if not any(c in ("area", "área") for c in cols_lower):
            return "v2"
    name_lower = " ".join(cols_lower)
    if "personal activo" in name_lower:
        return "v2"
    return "v1"


def normalizar_personal_activo(df: pd.DataFrame, adscripcion_resolver=None) -> pd.DataFrame:
    """Normaliza columnas a schema interno unificado."""
    columns = list(df.columns)
    version = detectar_version_personal(columns)

    rename: dict = {}
    for canon, keys in _COLUMNAS_V1.items():
        found = _mapear_columna(columns, keys)
        if found and found not in rename.values():
            rename[found] = canon

    out = df.rename(columns=rename)
    out.columns = [str(c).strip() for c in out.columns]

    # Unificar área / adscripción
    if "area" not in out.columns and "adscripcion" in out.columns:
        out["area"] = out["adscripcion"]
    elif "adscripcion" not in out.columns and "area" in out.columns:
        out["adscripcion"] = out["area"]

    if adscripcion_resolver is not None and "adscripcion" in out.columns:
        out = adscripcion_resolver.aplicar_columna(out, "adscripcion", "adscripcion_larga")
        if "area" in out.columns:
            mask = out["area"].astype(str).str.contains(" -> ", na=False)
            out.loc[~mask, "area"] = out.loc[~mask, "adscripcion_larga"].where(
                out.loc[~mask, "adscripcion_larga"].astype(str).str.len() > 0,
                out.loc[~mask, "area"],
            )

    # Nombre display para compatibilidad triada
    if "Nombre" not in out.columns:
        parts = []
        for col in ("nombre", "paterno", "materno"):
            if col in out.columns:
                parts.append(out[col].fillna("").astype(str))
        if parts:
            out["Nombre"] = parts[0]
            for p in parts[1:]:
                out["Nombre"] = out["Nombre"] + " " + p
            out["Nombre"] = out["Nombre"].str.strip()

    if "Puesto" not in out.columns and "puesto" in out.columns:
        out["Puesto"] = out["puesto"]
    if "CURP" not in out.columns and "curp" in out.columns:
        out["CURP"] = out["curp"]
    if "Estatus" not in out.columns and "estatus" in out.columns:
        out["Estatus"] = out["estatus"]
    if "Área" not in out.columns and "area" in out.columns:
        out["Área"] = out["area"]
    if "Región" not in out.columns and "region" in out.columns:
        out["Región"] = out["region"]

    out.attrs["rrhh_personal_version"] = version
    return out


def cargar_personal_activo(ruta, header_row: int | None = None, adscripcion_resolver=None) -> pd.DataFrame:
    if header_row is None:
        header_row = _detectar_header_row(ruta)
    df = pd.read_excel(ruta, header=header_row, engine="openpyxl")
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(how="all").reset_index(drop=True)
    return normalizar_personal_activo(df, adscripcion_resolver)
