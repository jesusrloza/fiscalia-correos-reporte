"""Punto de entrada: generar consolidado de correos de organigrama (v4)."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    ESTRUCTURA_FILE,
    ESTRUCTURA_JSON_FILE,
    INPUTS_DIR,
    INPUTS_GENERATED_DIR,
    NOMBRE_CONSOLIDADO_ORGANIGRAMA,
    USER_DOWNLOAD_FILE,
)
from src.fge_reporte.common.gw_loader import detectar_archivo_estructura, detectar_user_download
from src.fge_reporte.organigrama.consolidado.estructura import extraer_estructura_json
from src.fge_reporte.organigrama.consolidado.generador import generar_consolidado


def main():
    parser = argparse.ArgumentParser(
        description="Genera FGE_Correos_Organigrama_Consolidado_v4.xlsx desde estructura + Google Admin"
    )
    parser.add_argument("--estructura", default=ESTRUCTURA_FILE, help="Excel de estructura FGE (raw)")
    parser.add_argument("--google", default=USER_DOWNLOAD_FILE, help="User Download de Google Admin")
    parser.add_argument(
        "--json",
        default=None,
        help=f"Ruta del JSON intermedio (default: inputs/generated/{ESTRUCTURA_JSON_FILE})",
    )
    parser.add_argument(
        "--salida",
        default=None,
        help=f"Ruta del consolidado (default: inputs/generated/{NOMBRE_CONSOLIDADO_ORGANIGRAMA})",
    )
    parser.add_argument(
        "--solo-extraer-json",
        action="store_true",
        help="Solo extraer estructura_fge.json sin generar consolidado",
    )
    args = parser.parse_args()

    INPUTS_GENERATED_DIR.mkdir(parents=True, exist_ok=True)

    ruta_estructura = detectar_archivo_estructura(INPUTS_DIR, args.estructura)
    ruta_json = Path(args.json) if args.json else INPUTS_GENERATED_DIR / ESTRUCTURA_JSON_FILE
    ruta_salida = Path(args.salida) if args.salida else INPUTS_GENERATED_DIR / NOMBRE_CONSOLIDADO_ORGANIGRAMA

    print("=" * 60)
    print("  FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN")
    print("  Generación de consolidado organigrama (v4)")
    print("=" * 60)
    print(f"\n  Estructura : {ruta_estructura.name}")
    print(f"  JSON       : {ruta_json.name}")

    documento = extraer_estructura_json(ruta_estructura, ruta_json)
    print(f"  -> {documento['metadatos']['total_registros']} registros extraídos")

    if args.solo_extraer_json:
        print("\n[OK] JSON generado (--solo-extraer-json)")
        return

    ruta_google = detectar_user_download(INPUTS_DIR, args.google)
    print(f"  Google     : {ruta_google.name}")
    print(f"  Salida     : {ruta_salida.name}\n")

    stats = generar_consolidado(ruta_json, ruta_google, ruta_salida)
    if not stats["completo"]:
        print("[AVISO] El total de registros no coincide con el esperado. Revise la estructura.")
    print("[OK] Consolidado v4 generado")


if __name__ == "__main__":
    main()
