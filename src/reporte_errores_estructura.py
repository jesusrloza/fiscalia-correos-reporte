"""Punto de entrada: reporte de errores en Excel de estructura FGE."""
import argparse
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    ESTRUCTURA_FILE,
    INPUTS_DIR,
    OUTPUTS_ORGANIGRAMA_ERRORES_DIR,
    USER_DOWNLOAD_FILE,
)
from src.fge_reporte.common.gw_loader import detectar_archivo_estructura, detectar_user_download
from src.fge_reporte.organigrama.consolidado.generador import cargar_correos_google
from src.fge_reporte.organigrama.consolidado.validacion_estructura import (
    auditar_estructura,
    guardar_reporte,
    imprimir_resumen,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Audita el Excel de estructura FGE y genera reporte JSON de errores. "
            "Por defecto solo calidad de datos (acentos, separadores, dominios, etc.). "
            "Con --google también lista correos/alias documentados que no existen en User Download."
        )
    )
    parser.add_argument("--estructura", default=ESTRUCTURA_FILE, help="Excel de estructura FGE (raw)")
    parser.add_argument(
        "--google",
        nargs="?",
        const=True,
        default=None,
        metavar="ARCHIVO",
        help=(
            "Incluir correos y alias de estructura ausentes en Google Workspace. "
            "Sin ruta: auto-detecta User Download en inputs/. "
            "Con ruta: usa ese archivo."
        ),
    )
    parser.add_argument("--salida", default=None, help="Ruta del JSON de salida")
    args = parser.parse_args()

    ruta_estructura = detectar_archivo_estructura(INPUTS_DIR, args.estructura)

    correos_gw = None
    ruta_google = None
    if args.google is not None:
        ruta_google = (
            Path(args.google)
            if isinstance(args.google, str)
            else detectar_user_download(INPUTS_DIR, USER_DOWNLOAD_FILE)
        )
        correos_gw = cargar_correos_google(ruta_google)

    fecha = datetime.now().strftime("%Y%m%d")
    ruta_salida = (
        Path(args.salida)
        if args.salida
        else OUTPUTS_ORGANIGRAMA_ERRORES_DIR / f"errores_estructura_{fecha}.json"
    )

    print("=" * 60)
    print("  FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN")
    print("  Auditoría de estructura organigrama (V2)")
    print("=" * 60)
    print(f"\n  Estructura : {ruta_estructura.name}")
    if correos_gw is not None:
        print(f"  Modo       : calidad + propuestas sin GW")
        print(f"  Google     : {ruta_google.name}")
    else:
        print("  Modo       : solo calidad de datos (use --google para propuestas)")
    print(f"  Salida     : {ruta_salida.name}\n")

    documento = auditar_estructura(ruta_estructura, correos_gw=correos_gw)
    guardar_reporte(documento, ruta_salida)
    imprimir_resumen(documento, ruta_salida)
    print("[OK] Reporte de errores generado")


if __name__ == "__main__":
    main()
