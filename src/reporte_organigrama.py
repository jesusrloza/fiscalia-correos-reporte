"""Punto de entrada: reporte de correos por estructura orgánica."""
import argparse
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    INPUTS_DIR, OUTPUTS_ORGANIGRAMA_DIR, OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR,
    ORGANIGRAMA_FILE, USER_DOWNLOAD_FILE, ESTRUCTURA_FILE,
    ORGANIGRAMA_HEADER_ROW, ORGANIGRAMA_NIVEL, NIVELES_ORGANIGRAMA, PERIODOS_ACCESO, FECHA_REFERENCIA,
    NOMBRE_EXCEL_CRUCE_ORGANIGRAMA, NOMBRE_EXCEL_CLASIFICADOS,
    NOMBRE_EXCEL_ANALISIS_ORGANIGRAMA, NOMBRE_EXCEL_SIN_CORREO_AREA,
    NOMBRE_EXCEL_CORREO_SIN_ACCESO, nombre_pdf_organigrama,
)
from src.fge_reporte.common.gw_loader import (
    cargar_user_download,
    consolidado_organigrama_disponible,
    detectar_archivo_estructura,
    detectar_user_download,
    preparar_nombres_user_download,
)
from src.generar_consolidado_organigrama import ejecutar_generacion_consolidado
from src.fge_reporte.organigrama.hierarchy import filtrar_universo_nivel
from src.fge_reporte.organigrama.loader import cargar_organigrama
from src.fge_reporte.organigrama.email_parser import expandir_correos
from src.fge_reporte.organigrama.email_classifier import clasificar_correos, agregar_por_unidad
from src.fge_reporte.organigrama.gw_join import unir_con_gw, consolidar_unidades
from src.fge_reporte.organigrama.analyzer import (
    preparar_unidades_para_embudo, generar_resumen_organigrama, metricas_cobertura_area,
)
from src.fge_reporte.organigrama.excel_reporter import (
    generar_excel_clasificados, generar_excel_cruce, generar_excel_analisis, generar_excel_brechas,
)
from src.fge_reporte.organigrama.pdf_reporter import generar_pdf


def _imprimir_sanity_carga(df_unidades, df_correos, nivel):
    print(f"  -> {len(df_unidades)} renglones en consolidado")
    if "nivel_renglon" in df_unidades.columns:
        print(f"  -> Profundidad renglón: {df_unidades['nivel_renglon'].value_counts().to_dict()}")
    universo = filtrar_universo_nivel(df_unidades, nivel)
    print(f"  -> Universo de análisis ({nivel}): {len(universo)} renglones")
    print(f"  -> Unidad efectiva resuelta: {df_unidades['nivel'].value_counts().to_dict()}")
    emails = df_correos["email"].dropna()
    print(f"  -> {len(emails)} correos parseados, {emails.nunique()} únicos")
    multi = df_unidades["correos_raw"].astype(str).str.count("@") > 1
    print(f"  -> {multi.sum()} filas con múltiples correos")
    if multi.any():
        print("  -> Muestra multi-correo:")
        for _, r in df_unidades[multi].head(3).iterrows():
            print(f"      {r['unidad_efectiva']}: {r['correos_raw']}")


def _imprimir_sanity_clasificacion(df_correos, df_por_unidad):
    conteos = df_correos["clasificacion"].value_counts().to_dict()
    print(f"  -> Clasificación: {conteos}")
    pct_area = round(df_por_unidad["tiene_correo_area"].mean() * 100, 1)
    print(f"  -> Unidades con correo de área: {df_por_unidad['tiene_correo_area'].sum()} ({pct_area}%)")


def _asegurar_consolidado_organigrama(sin_regenerar: bool = False) -> None:
    if ORGANIGRAMA_FILE:
        return
    if consolidado_organigrama_disponible():
        return

    if sin_regenerar:
        raise FileNotFoundError(
            f"No hay consolidado v4 en {OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR}. "
            "Ejecute generar_consolidado_organigrama.py o omita --sin-regenerar-consolidado."
        )

    faltantes: list[str] = []
    try:
        detectar_archivo_estructura(INPUTS_DIR, ESTRUCTURA_FILE)
    except FileNotFoundError:
        faltantes.append("inputs/organigrama/ (Excel estructura V2 FGE-DGTIPE-...)")
    try:
        detectar_user_download(INPUTS_DIR, USER_DOWNLOAD_FILE)
    except FileNotFoundError:
        faltantes.append("inputs/google_workspace/ (User Download)")

    if faltantes:
        raise FileNotFoundError(
            "No se puede regenerar el consolidado; faltan insumos:\n  - "
            + "\n  - ".join(faltantes)
            + "\nEjecute: python src/generar_consolidado_organigrama.py"
        )

    print("\n[Preflight] Regenerando consolidado v4...")
    stats = ejecutar_generacion_consolidado(verbose=True)
    if not stats.get("completo", True):
        print("[AVISO] El consolidado generado puede estar incompleto. Revise la estructura.")
    print("[Preflight] Consolidado listo.\n")


def ejecutar_pipeline(
    solo_carga: bool = False,
    solo_clasificacion: bool = False,
    sin_pdf: bool = False,
    nivel: str | None = None,
    debug: bool = False,
    sin_regenerar_consolidado: bool = False,
):
    nivel = (nivel or ORGANIGRAMA_NIVEL).upper()
    fecha_ref = FECHA_REFERENCIA or datetime.now()
    print("=" * 60)
    print("  FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN")
    print("  Reporte – Correos por Estructura Orgánica")
    print(f"  Fecha de referencia: {fecha_ref.strftime('%d/%m/%Y %H:%M')}")
    print(f"  Nivel de análisis: {nivel}")
    print("=" * 60)

    OUTPUTS_ORGANIGRAMA_DIR.mkdir(parents=True, exist_ok=True)

    _asegurar_consolidado_organigrama(sin_regenerar=sin_regenerar_consolidado)

    print("\n[Carga] Cargando organigrama...")
    df_unidades = cargar_organigrama(INPUTS_DIR, ORGANIGRAMA_FILE, ORGANIGRAMA_HEADER_ROW, nivel=nivel)
    df_correos = expandir_correos(df_unidades)
    _imprimir_sanity_carga(df_unidades, df_correos, nivel)
    if debug:
        OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR.mkdir(parents=True, exist_ok=True)
        df_unidades.to_csv(
            OUTPUTS_INTERMEDIOS_ORGANIGRAMA_DIR / "unidades_efectivas.csv",
            index=False, encoding="utf-8-sig",
        )

    if solo_carga:
        print("\n[OK] Modo --solo-carga completado")
        return

    print("\n[Clasificacion] Clasificando correos (area vs. nominal)...")
    df_gw = preparar_nombres_user_download(cargar_user_download(INPUTS_DIR, USER_DOWNLOAD_FILE))
    df_correos_clas = clasificar_correos(df_correos, df_gw, df_unidades)
    df_por_unidad = agregar_por_unidad(df_correos_clas)
    _imprimir_sanity_clasificacion(df_correos_clas, df_por_unidad)

    generar_excel_clasificados(
        df_por_unidad, df_correos_clas,
        OUTPUTS_ORGANIGRAMA_DIR / NOMBRE_EXCEL_CLASIFICADOS,
    )

    if solo_clasificacion:
        print("\n[OK] Modo --solo-clasificacion completado")
        return

    print("\n[Cruce] Cruzando con Google Workspace...")
    df_correos_gw = unir_con_gw(df_correos_clas, df_gw, fecha_ref)
    df_consolidado = consolidar_unidades(df_correos_gw, df_por_unidad)
    df_analisis = preparar_unidades_para_embudo(df_consolidado, fecha_ref, PERIODOS_ACCESO)

    df_por_unidad_u = filtrar_universo_nivel(df_por_unidad, nivel)
    df_analisis_u = filtrar_universo_nivel(df_analisis, nivel)

    cobertura = metricas_cobertura_area(df_por_unidad_u)
    resumen = generar_resumen_organigrama(df_analisis_u, PERIODOS_ACCESO)

    print(f"  -> Universo: {cobertura['total_unidades']} renglones (nivel {nivel})")
    print(f"  -> {cobertura['con_correo_area']} unidades con correo de área ({cobertura['pct_correo_area']}%)")
    print(f"  -> {resumen['General']['con_acceso']} con acceso activo")

    print("\n[Reportes] Generando reportes...")
    generar_excel_cruce(df_analisis, OUTPUTS_ORGANIGRAMA_DIR / NOMBRE_EXCEL_CRUCE_ORGANIGRAMA)
    generar_excel_analisis(
        resumen, cobertura, PERIODOS_ACCESO,
        OUTPUTS_ORGANIGRAMA_DIR / NOMBRE_EXCEL_ANALISIS_ORGANIGRAMA, fecha_ref, nivel_config=nivel,
    )
    generar_excel_brechas(
        df_analisis_u,
        OUTPUTS_ORGANIGRAMA_DIR / NOMBRE_EXCEL_SIN_CORREO_AREA,
        OUTPUTS_ORGANIGRAMA_DIR / NOMBRE_EXCEL_CORREO_SIN_ACCESO,
        df_gw=df_gw,
    )

    if not sin_pdf:
        generar_pdf(
            resumen, cobertura, PERIODOS_ACCESO,
            OUTPUTS_ORGANIGRAMA_DIR / nombre_pdf_organigrama(fecha_ref), fecha_ref,
            nivel_config=nivel,
        )

    print("\n" + "=" * 60)
    print("  [OK] Reporte organigrama completado")
    print(f"  Archivos en: {OUTPUTS_ORGANIGRAMA_DIR}")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Reporte de correos por organigrama FGE")
    parser.add_argument("--solo-carga", action="store_true", help="Solo cargar y validar organigrama")
    parser.add_argument("--solo-clasificacion", action="store_true", help="Hasta clasificación de correos")
    parser.add_argument("--sin-pdf", action="store_true", help="Generar Excel sin PDF")
    parser.add_argument("--debug", action="store_true", help="Exportar CSV debug a outputs/intermedios/")
    parser.add_argument(
        "--nivel",
        choices=NIVELES_ORGANIGRAMA,
        default=None,
        help=f"Nivel de unidad efectiva (default: {ORGANIGRAMA_NIVEL})",
    )
    parser.add_argument(
        "--sin-regenerar-consolidado",
        action="store_true",
        help="No regenerar consolidado v4 si falta en outputs/intermedios/organigrama/",
    )
    args = parser.parse_args()
    ejecutar_pipeline(
        args.solo_carga,
        args.solo_clasificacion,
        args.sin_pdf,
        nivel=args.nivel,
        debug=args.debug,
        sin_regenerar_consolidado=args.sin_regenerar_consolidado,
    )


if __name__ == "__main__":
    main()
