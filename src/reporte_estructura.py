"""Punto de entrada: reporte de correos de área por ESTRUCTURA RRHH."""
import argparse
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    INPUTS_DIR,
    OUTPUTS_ESTRUCTURA_DIR,
    OUTPUTS_ESTRUCTURA_DUPLICADOS_DIR,
    USER_DOWNLOAD_FILE,
    PUESTOS_ESTRUCTURA_CONFIG,
    NOMBRE_EXCEL_CORREOS_AREA_PENDIENTES,
    NOMBRE_EXCEL_CRUCE_ESTRUCTURA,
    FECHA_REFERENCIA,
)
from src.fge_reporte.common.gw_loader import cargar_user_download, preparar_nombres_user_download
from src.fge_reporte.estructura.loader import (
    agrupar_por_unidad,
    cargar_estructura_rrhh,
    filtrar_por_config,
)
from src.fge_reporte.estructura.puesto_config import cargar_config_puestos, df_config_puestos
from src.fge_reporte.estructura.crosswalk_v2 import aplicar_crosswalk
from src.fge_reporte.estructura.analyzer import analizar_cobertura, metricas_resumen, resumen_por_dimension
from src.fge_reporte.estructura.excel_reporter import generar_excel_cruce, generar_excel_pendientes
from src.fge_reporte.estructura.duplicados import generar_reportes_duplicados


def ejecutar_pipeline(
    solo_carga: bool = False,
    duplicados: bool = False,
    excluir_triada: bool = False,
    config_puestos: str | None = None,
):
    fecha_ref = FECHA_REFERENCIA or datetime.now()
    print("=" * 60)
    print("  FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN")
    print("  Reporte – Correos de Área por ESTRUCTURA RRHH")
    print(f"  Fecha de referencia: {fecha_ref.strftime('%d/%m/%Y %H:%M')}")
    print("=" * 60)

    OUTPUTS_ESTRUCTURA_DIR.mkdir(parents=True, exist_ok=True)

    print("\n[Carga] Cargando ESTRUCTURA RRHH...")
    df_raw = cargar_estructura_rrhh(INPUTS_DIR)
    print(f"  -> {len(df_raw)} registros en plantilla")

    config = cargar_config_puestos(config_puestos or PUESTOS_ESTRUCTURA_CONFIG)
    df_filtrado = filtrar_por_config(df_raw, config)
    df_unidades = agrupar_por_unidad(df_filtrado)
    print(f"  -> {len(df_filtrado)} registros con puesto incluido")
    print(f"  -> {len(df_unidades)} unidades (CENTRO + puesto)")

    if solo_carga:
        print("\n[OK] Modo --solo-carga completado")
        return

    print("\n[Crosswalk] Cruzando con estructura V2...")
    df_cross = aplicar_crosswalk(df_unidades, inputs_dir=INPUTS_DIR)
    estados = df_cross["crosswalk_estado"].value_counts().to_dict()
    print(f"  -> Crosswalk: {estados}")

    print("\n[GW] Cargando Google Workspace...")
    df_gw = preparar_nombres_user_download(cargar_user_download(INPUTS_DIR, USER_DOWNLOAD_FILE))
    print(f"  -> {len(df_gw)} usuarios en GW")

    print("\n[Análisis] Verificando cobertura de correos de área...")
    df_analisis = analizar_cobertura(df_cross, df_gw)
    resumen = metricas_resumen(df_analisis)
    print(f"  -> Pendientes: {resumen['pendiente_crear']}")
    print(f"  -> Sin propuesta: {resumen['sin_propuesta']}")
    print(f"  -> Cubiertos: {resumen['cubierto']}")
    print(f"  -> Crosswalk: {resumen['pct_crosswalk']}%")

    print("\n[Reportes] Generando Excel...")
    generar_excel_pendientes(
        df_analisis,
        resumen,
        resumen_por_dimension(df_analisis, "puesto_canonico"),
        resumen_por_dimension(df_analisis, "adscripcion"),
        df_config_puestos(config),
        OUTPUTS_ESTRUCTURA_DIR / NOMBRE_EXCEL_CORREOS_AREA_PENDIENTES,
    )
    generar_excel_cruce(df_analisis, OUTPUTS_ESTRUCTURA_DIR / NOMBRE_EXCEL_CRUCE_ESTRUCTURA)

    if duplicados:
        print("\n[Duplicados] Generando reportes de duplicidad...")
        OUTPUTS_ESTRUCTURA_DUPLICADOS_DIR.mkdir(parents=True, exist_ok=True)
        generar_reportes_duplicados(
            df_raw, df_analisis, df_gw,
            OUTPUTS_ESTRUCTURA_DUPLICADOS_DIR,
            excluir_triada=excluir_triada,
        )

    print("\n" + "=" * 60)
    print("  [OK] Reporte estructura completado")
    print(f"  Archivos en: {OUTPUTS_ESTRUCTURA_DIR}")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Reporte de correos de área por ESTRUCTURA RRHH")
    parser.add_argument("--solo-carga", action="store_true", help="Solo cargar y validar ESTRUCTURA")
    parser.add_argument("--duplicados", action="store_true", help="Incluir reportes de duplicidad (Fase 2)")
    parser.add_argument("--excluir-triada", action="store_true", help="Excluir cuentas de triada en duplicados")
    parser.add_argument("--config-puestos", default=None, help="Ruta a config/puestos_estructura.json")
    args = parser.parse_args()
    ejecutar_pipeline(
        solo_carga=args.solo_carga,
        duplicados=args.duplicados,
        excluir_triada=args.excluir_triada,
        config_puestos=args.config_puestos,
    )


if __name__ == "__main__":
    main()
