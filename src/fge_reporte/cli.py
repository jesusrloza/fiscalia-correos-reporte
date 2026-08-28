"""CLI única — fiscalia-reporte."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Raíz del proyecto (config.py) en el path al ejecutar como entry point instalado
_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fiscalia-reporte",
        description="Sistema de reportes de correos institucionales — FGE Michoacán",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p_run = sub.add_parser("run", help="Generar reportes habilitados")
    p_run.add_argument("--config", default=None, help="Ruta a reportes.yaml")
    p_run.add_argument("--solo", default=None, help="IDs separados por coma (ej. triada_cruce,estructura_pendientes)")
    p_run.add_argument("-q", "--quiet", action="store_true")

    p_val = sub.add_parser("validar", help="Validar insumos y configuración sin generar")
    p_val.add_argument("--config", default=None)

    p_list = sub.add_parser("listar", help="Listar catálogo de reportes")
    p_list.add_argument("--config", default=None)

    args = parser.parse_args(argv)
    config_path = Path(args.config) if getattr(args, "config", None) else None

    from src.fge_reporte.core.orchestrator import ejecutar, listar, validar

    if args.comando == "validar":
        _, errores = validar(config_path)
        if errores:
            print("Errores de validación:")
            for e in errores:
                print(f"  - {e}")
            return 1
        print("[OK] Configuración e insumos válidos.")
        return 0

    if args.comando == "listar":
        listar(config_path)
        return 0

    if args.comando == "run":
        solo = [s.strip() for s in args.solo.split(",")] if args.solo else None
        try:
            ejecutar(config_path, solo_ids=solo, verbose=not args.quiet)
        except Exception as e:
            print(f"[ERROR] {e}", file=sys.stderr)
            return 1
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
