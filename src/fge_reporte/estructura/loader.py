"""Carga de la plantilla RRHH ESTRUCTURA.xlsx."""
from pathlib import Path

import pandas as pd

from config import ESTRUCTURA_RRHH_FILE, INPUTS_DIR
from src.fge_reporte.common.gw_loader import detectar_archivo_estructura_rrhh as _detectar_gw
from src.fge_reporte.common.text import normalizar_nombre
from src.fge_reporte.estructura.puesto_config import (
    cargar_config_puestos,
    normalizar_puesto,
    resolver_inclusion,
)


def detectar_archivo_estructura_rrhh(inputs_dir: Path, archivo: str | None = None) -> Path:
    return _detectar_gw(inputs_dir, archivo)


def _mapear_columnas(df: pd.DataFrame) -> pd.DataFrame:
    rename = {}
    for col in df.columns:
        cl = str(col).strip().lower()
        if cl == "categoria":
            rename[col] = "categoria"
        elif cl == "paterno":
            rename[col] = "paterno"
        elif cl == "materno":
            rename[col] = "materno"
        elif cl == "nombres":
            rename[col] = "nombres"
        elif cl == "adscripcion":
            rename[col] = "adscripcion"
        elif cl == "centro":
            rename[col] = "centro"
        elif cl == "localidad":
            rename[col] = "localidad"
        elif cl == "puesto":
            rename[col] = "puesto"
        elif cl == "curp":
            rename[col] = "curp"
    return df.rename(columns=rename)


def _es_vacante(row: pd.Series) -> bool:
    campos = [row.get("paterno"), row.get("materno"), row.get("nombres"), row.get("curp")]
    return all(not str(v).strip() or str(v).strip().lower() in ("nan", "none", "vacante") for v in campos)


def cargar_estructura_rrhh(
    inputs_dir: Path | None = None,
    archivo: str | None = None,
) -> pd.DataFrame:
    inputs_dir = inputs_dir or INPUTS_DIR
    ruta = detectar_archivo_estructura_rrhh(inputs_dir, archivo or ESTRUCTURA_RRHH_FILE)
    print(f"  -> ESTRUCTURA RRHH: {ruta.name}")

    df = pd.read_excel(ruta, sheet_name=0, engine="openpyxl")
    df = _mapear_columnas(df)
    df = df.dropna(how="all").reset_index(drop=True)

    requeridas = {"categoria", "paterno", "materno", "nombres", "centro", "puesto"}
    faltantes = requeridas - set(df.columns)
    if faltantes:
        raise ValueError(f"Columnas faltantes en ESTRUCTURA: {faltantes}")

    for col in ("paterno", "materno", "nombres", "adscripcion", "centro", "localidad", "puesto", "curp"):
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().replace({"nan": "", "None": ""})

    df["categoria"] = pd.to_numeric(df["categoria"], errors="coerce").astype("Int64")
    df["puesto_canonico"] = df["puesto"].apply(normalizar_puesto)
    df["nombre_completo"] = (
        df["paterno"].fillna("") + " " + df["materno"].fillna("") + " " + df["nombres"].fillna("")
    ).str.strip()
    df["nombre_para_match"] = (
        df["nombres"].fillna("") + " " + df["paterno"].fillna("") + " " + df["materno"].fillna("")
    ).str.strip()
    df["nombre_norm"] = df["nombre_completo"].apply(normalizar_nombre)
    df["nombre_norm_match"] = df["nombre_para_match"].apply(normalizar_nombre)
    df["vacante"] = df.apply(_es_vacante, axis=1)
    df["id_renglon"] = range(1, len(df) + 1)
    return df


def filtrar_por_config(df: pd.DataFrame, config: dict | None = None) -> pd.DataFrame:
    config = config or cargar_config_puestos()
    mask = df["puesto_canonico"].map(lambda p: resolver_inclusion(p, config))
    return df[mask].copy()


def agrupar_por_unidad(df: pd.DataFrame) -> pd.DataFrame:
    """Una fila por (CENTRO, puesto_canonico); ante empate, menor categoría (mayor rango)."""
    if df.empty:
        return df.copy()

    ordenado = df.sort_values(["centro", "puesto_canonico", "categoria", "id_renglon"])
    agrupado = (
        ordenado.groupby(["centro", "puesto_canonico"], as_index=False)
        .first()
        .reset_index(drop=True)
    )
    agrupado["id_unidad"] = range(1, len(agrupado) + 1)
    return agrupado
