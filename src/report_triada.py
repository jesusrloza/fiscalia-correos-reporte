"""Punto de entrada: reporte de adopción de correos en la triada."""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    INPUTS_DIR, OUTPUTS_TRIADA_DIR, RRHH_FILE, USER_DOWNLOAD_FILE,
    RRHH_HEADER_ROW, SOLO_ACTIVOS, COLUMNA_ESTATUS, VALOR_ACTIVO,
    PATRONES_TRIADA, EXCLUSIONES_PUESTO, UMBRAL_MATCHING, UMBRAL_DUDOSO, UMBRAL_APELLIDO,
    PERIODOS_ACCESO, NOMBRE_EXCEL_CRUCE, NOMBRE_EXCEL_ANALISIS, nombre_pdf_triada,
    NOMBRE_DUDOSOS, FECHA_REFERENCIA,
)
from src.fge_reporte.common.gw_loader import cargar_user_download, preparar_nombres_user_download
from src.fge_reporte.common.funnel import analizar_embudo
from src.fge_reporte.triada.rrhh_loader import cargar_rrhh
from src.fge_reporte.triada.classifier import clasificar_triada
from src.fge_reporte.triada.matcher import realizar_matching
from src.fge_reporte.triada.analyzer import generar_resumen_triada
from src.fge_reporte.triada.excel_reporter import generar_excel_cruce, generar_excel_analisis, generar_excel_dudosos
from src.fge_reporte.triada.pdf_reporter import generar_pdf


def main():
    fecha_ref = FECHA_REFERENCIA or datetime.now()
    print("=" * 60)
    print("  FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN")
    print("  Reporte – Adopción de Correos (Triada)")
    print(f"  Fecha de referencia: {fecha_ref.strftime('%d/%m/%Y %H:%M')}")
    print("=" * 60)

    OUTPUTS_TRIADA_DIR.mkdir(parents=True, exist_ok=True)

    print("\n[Carga] Cargando archivos...")
    df_rrhh = cargar_rrhh(INPUTS_DIR, RRHH_FILE, RRHH_HEADER_ROW)
    df_gw = cargar_user_download(INPUTS_DIR, USER_DOWNLOAD_FILE)
    print(f"  -> RRHH: {len(df_rrhh)} registros")
    print(f"  -> User Download: {len(df_gw)} registros")

    if SOLO_ACTIVOS and COLUMNA_ESTATUS in df_rrhh.columns:
        df_rrhh = df_rrhh[df_rrhh[COLUMNA_ESTATUS].str.strip().str.lower() == VALOR_ACTIVO.lower()]
        print(f"  -> Activos: {len(df_rrhh)}")

    col_puesto = next((c for c in df_rrhh.columns if "puesto" in c.lower()), None)
    if col_puesto is None:
        print("  [ERROR] No se encontro columna 'Puesto' en RRHH")
        sys.exit(1)

    print("\n[Triada] Identificando la triada...")
    df_rrhh["tipo_triada"] = df_rrhh[col_puesto].apply(
        lambda p: clasificar_triada(p, PATRONES_TRIADA, EXCLUSIONES_PUESTO)
    )
    df_triada = df_rrhh[df_rrhh["tipo_triada"].notna()].copy()
    print(f"  -> Total triada: {len(df_triada)}")

    print("\n[GW] Preparando Google Workspace...")
    df_gw = preparar_nombres_user_download(df_gw)

    print("\n[Matching] Realizando fuzzy matching...")
    df_triada = realizar_matching(df_triada, df_gw, UMBRAL_MATCHING, UMBRAL_DUDOSO, UMBRAL_APELLIDO)

    print("\n[Analisis] Analizando embudo...")
    df_triada = analizar_embudo(df_triada, fecha_ref, PERIODOS_ACCESO)
    resumen = generar_resumen_triada(df_triada, PERIODOS_ACCESO)
    for grupo, m in resumen.items():
        print(f"  [{grupo}] Total={m['total']}, Correo={m['con_correo']} ({m['pct_correo']}%), Acceso={m['con_acceso']} ({m['pct_acceso']}%)")

    print("\n[Reportes] Generando reportes...")
    generar_excel_cruce(df_triada, OUTPUTS_TRIADA_DIR / NOMBRE_EXCEL_CRUCE)
    generar_excel_analisis(resumen, PERIODOS_ACCESO, OUTPUTS_TRIADA_DIR / NOMBRE_EXCEL_ANALISIS, fecha_ref)
    generar_pdf(df_triada, resumen, PERIODOS_ACCESO, OUTPUTS_TRIADA_DIR / nombre_pdf_triada(fecha_ref), fecha_ref)
    generar_excel_dudosos(df_triada, OUTPUTS_TRIADA_DIR / NOMBRE_DUDOSOS)

    print("\n" + "=" * 60)
    print("  [OK] Reporte triada completado")
    print(f"  Archivos en: {OUTPUTS_TRIADA_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
