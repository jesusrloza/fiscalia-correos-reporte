"""Carga del archivo de RRHH personal activo."""
from pathlib import Path

from src.fge_reporte.common.gw_loader import detectar_archivo_rrhh_personal
from src.fge_reporte.core.adscripcion_resolver import AdscripcionResolver
from src.fge_reporte.core.personal_activo_adapter import cargar_personal_activo


def cargar_rrhh(
    inputs_dir: Path,
    archivo: str | None,
    header_row: int | None = None,
    adscripcion_resolver: AdscripcionResolver | None = None,
):
    ruta = detectar_archivo_rrhh_personal(inputs_dir, archivo)
    print(f"  -> RRHH: {ruta.name}")
    resolver = adscripcion_resolver or AdscripcionResolver()
    return cargar_personal_activo(ruta, header_row=header_row, adscripcion_resolver=resolver)
