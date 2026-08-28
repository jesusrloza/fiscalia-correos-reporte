"""Generación consolidado organigrama v4."""
from __future__ import annotations

from pathlib import Path

from config import (
    ESTRUCTURA_FILE,
    ESTRUCTURA_JSON_FILE,
    INPUTS_DIR,
    NOMBRE_CONSOLIDADO_ORGANIGRAMA,
    OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR,
    USER_DOWNLOAD_FILE,
)
from src.fge_reporte.common.gw_loader import detectar_archivo_estructura, detectar_user_download
from src.fge_reporte.organigrama.consolidado.estructura import extraer_estructura_json
from src.fge_reporte.organigrama.consolidado.generador import generar_consolidado


def ejecutar_generacion_consolidado(
    *,
    estructura: str | None = None,
    google: str | None = None,
    json_path: Path | None = None,
    salida: Path | None = None,
    solo_extraer_json: bool = False,
    verbose: bool = True,
) -> dict:
    OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR.mkdir(parents=True, exist_ok=True)

    ruta_estructura = detectar_archivo_estructura(INPUTS_DIR, estructura or ESTRUCTURA_FILE)
    ruta_json = json_path or OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR / ESTRUCTURA_JSON_FILE
    ruta_salida = salida or OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR / NOMBRE_CONSOLIDADO_ORGANIGRAMA

    if verbose:
        print(f"  Estructura : {ruta_estructura.name}")
        print(f"  JSON       : {ruta_json.name}")

    documento = extraer_estructura_json(ruta_estructura, ruta_json)
    if verbose:
        print(f"  -> {documento['metadatos']['total_registros']} registros extraídos")

    if solo_extraer_json:
        return {"solo_json": True, "json": ruta_json, "registros": documento["metadatos"]["total_registros"]}

    ruta_google = detectar_user_download(INPUTS_DIR, google or USER_DOWNLOAD_FILE)
    if verbose:
        print(f"  Google     : {ruta_google.name}")
        print(f"  Salida     : {ruta_salida.name}")

    stats = generar_consolidado(ruta_json, ruta_google, ruta_salida)
    stats["salida"] = ruta_salida
    stats["json"] = ruta_json
    return stats
