"""Reporte de infractores de políticas de correo."""
import argparse
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import FECHA_REFERENCIA, NOMBRE_EXCEL_INFRACTORES, OUTPUTS_POLITICAS_DIR, POLITICAS_CORREO_CONFIG
from src.fge_reporte.politicas.analyzer import cargar_politicas, evaluar_todas
from src.fge_reporte.politicas.excel_reporter import generar_excel_infractores


def main():
    parser = argparse.ArgumentParser(description="Reporte de infractores de políticas de correo FGE")
    parser.add_argument("--config", default=None, help="Ruta a config/politicas_correo.json")
    parser.add_argument("--salida", default=None, help="Ruta del Excel de salida")
    args = parser.parse_args()

    fecha_ref = FECHA_REFERENCIA or datetime.now()
    print("=" * 60)
    print("  FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN")
    print("  Reporte – Infractores de Políticas de Correo")
    print(f"  Fecha de referencia: {fecha_ref.strftime('%d/%m/%Y %H:%M')}")
    print("=" * 60)

    OUTPUTS_POLITICAS_DIR.mkdir(parents=True, exist_ok=True)
    reglas = cargar_politicas(args.config or POLITICAS_CORREO_CONFIG)
    print(f"\n[Políticas] {len(reglas)} reglas activas")

    df = evaluar_todas(reglas)
    print(f"  -> {len(df)} infracciones detectadas")

    ruta = Path(args.salida) if args.salida else OUTPUTS_POLITICAS_DIR / NOMBRE_EXCEL_INFRACTORES
    generar_excel_infractores(df, reglas, ruta)

    print("\n" + "=" * 60)
    print("  [OK] Reporte políticas completado")
    print(f"  Archivo: {ruta}")
    print("=" * 60)


if __name__ == "__main__":
    main()
