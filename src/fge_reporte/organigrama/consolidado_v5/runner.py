"""Entrada de generación del consolidado organigrama v5."""
from __future__ import annotations

from pathlib import Path

from config import (
    ESTRUCTURA_FILE,
    INPUTS_DIR,
    NOMBRE_CONSOLIDADO_ORGANIGRAMA_V5,
    OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR,
    USER_DOWNLOAD_FILE,
)
from src.fge_reporte.common.gw_loader import detectar_archivo_estructura, detectar_user_download
from src.fge_reporte.organigrama.consolidado_v5.generador import generar_consolidado_v5


def ejecutar_generacion_v5(
    *,
    estructura: str | None = None,
    google: str | None = None,
    salida: Path | None = None,
    verbose: bool = True,
    df_gw=None,
) -> dict:
    OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR.mkdir(parents=True, exist_ok=True)
    ruta_estructura = detectar_archivo_estructura(INPUTS_DIR, estructura or ESTRUCTURA_FILE)
    ruta_google = detectar_user_download(INPUTS_DIR, google or USER_DOWNLOAD_FILE)
    ruta_salida = salida or OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR / NOMBRE_CONSOLIDADO_ORGANIGRAMA_V5
    if verbose:
        print(f"  Estructura : {ruta_estructura.name}")
        print(f"  Google     : {ruta_google.name}")
        print(f"  Salida     : {ruta_salida.name}")
    return generar_consolidado_v5(
        ruta_estructura, ruta_google, ruta_salida, df_gw=df_gw, verbose=verbose
    )
