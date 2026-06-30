"""Punto de entrada principal del sistema de reporteo."""
import sys
import os
from pathlib import Path
from datetime import datetime

# Asegurar que el directorio raíz esté en el path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    INPUTS_DIR, OUTPUTS_DIR, RRHH_FILE, USER_DOWNLOAD_FILE,
    RRHH_HEADER_ROW, SOLO_ACTIVOS, COLUMNA_ESTATUS, VALOR_ACTIVO,
    PATRONES_TRIADA, EXCLUSIONES_PUESTO, UMBRAL_MATCHING, UMBRAL_DUDOSO, UMBRAL_APELLIDO,
    PERIODOS_ACCESO, NOMBRE_EXCEL_CRUCE, NOMBRE_EXCEL_ANALISIS, nombre_pdf, NOMBRE_DUDOSOS,
    FECHA_REFERENCIA,
)
from src.data_loader import cargar_rrhh, cargar_user_download, preparar_nombres_user_download
from src.matcher import realizar_matching
from src.analyzer import analizar_embudo, generar_resumen
from src.excel_reporter import generar_excel_cruce, generar_excel_analisis, generar_excel_dudosos
from src.pdf_reporter import generar_pdf


def clasificar_triada(puesto: str) -> str | None:
    """Clasifica un puesto en tipo de triada o None si no pertenece."""
    if not isinstance(puesto, str):
        return None
    puesto_upper = puesto.upper()

    # Verificar exclusiones
    for excl in EXCLUSIONES_PUESTO:
        if excl.upper() in puesto_upper:
            return None

    # Verificar patrones de triada
    for tipo, patrones in PATRONES_TRIADA.items():
        for patron in patrones:
            if patron.upper() in puesto_upper:
                return tipo
    return None


def main():
    """Ejecuta el pipeline completo de análisis."""
    fecha_ref = FECHA_REFERENCIA or datetime.now()
    print("=" * 60)
    print("  FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN")
    print("  Sistema de Reporteo – Adopción de Correos")
    print(f"  Fecha de referencia: {fecha_ref.strftime('%d/%m/%Y %H:%M')}")
    print("=" * 60)

    # Asegurar que existe el directorio de salida
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Cargar datos
    print("\n📂 Cargando archivos...")
    try:
        df_rrhh = cargar_rrhh(INPUTS_DIR, RRHH_FILE, RRHH_HEADER_ROW)
    except FileNotFoundError as e:
        print(f"  ❌ Error: {e}")
        print("  Coloca el archivo Excel de RRHH en la carpeta inputs/")
        sys.exit(1)

    try:
        df_gw = cargar_user_download(INPUTS_DIR, USER_DOWNLOAD_FILE)
    except FileNotFoundError as e:
        print(f"  ❌ Error: {e}")
        print("  Coloca el archivo CSV/Excel de User Download en la carpeta inputs/")
        sys.exit(1)

    print(f"  → RRHH: {len(df_rrhh)} registros")
    print(f"  → User Download: {len(df_gw)} registros")

    # 2. Filtrar activos
    if SOLO_ACTIVOS and COLUMNA_ESTATUS in df_rrhh.columns:
        df_rrhh = df_rrhh[df_rrhh[COLUMNA_ESTATUS].str.strip().str.lower() == VALOR_ACTIVO.lower()]
        print(f"  → Activos: {len(df_rrhh)}")

    # 3. Identificar triada
    print("\n🔍 Identificando la triada...")
    # Buscar columna Puesto (puede tener variantes)
    col_puesto = None
    for c in df_rrhh.columns:
        if "puesto" in c.lower():
            col_puesto = c
            break
    if col_puesto is None:
        print("  ❌ No se encontró columna 'Puesto' en RRHH")
        print(f"  Columnas disponibles: {list(df_rrhh.columns)}")
        sys.exit(1)

    df_rrhh["tipo_triada"] = df_rrhh[col_puesto].apply(clasificar_triada)
    df_triada = df_rrhh[df_rrhh["tipo_triada"].notna()].copy()
    print(f"  → Total triada: {len(df_triada)}")
    for tipo in sorted(df_triada["tipo_triada"].unique()):
        n = (df_triada["tipo_triada"] == tipo).sum()
        print(f"    • {tipo}: {n}")

    # 4. Preparar User Download
    print("\n🔗 Preparando datos de Google Workspace...")
    df_gw = preparar_nombres_user_download(df_gw)
    print(f"  → Nombres normalizados: {len(df_gw)}")

    # 5. Fuzzy matching
    print("\n🧩 Realizando fuzzy matching...")
    df_triada = realizar_matching(
        df_triada, df_gw, UMBRAL_MATCHING, UMBRAL_DUDOSO, UMBRAL_APELLIDO
    )

    # 6. Análisis de embudo
    print("\n📊 Analizando embudo de adopción...")
    df_triada = analizar_embudo(df_triada, fecha_ref, PERIODOS_ACCESO)
    resumen = generar_resumen(df_triada, PERIODOS_ACCESO)

    # Imprimir resumen
    for grupo, m in resumen.items():
        print(f"  [{grupo}] Total={m['total']}, Correo={m['con_correo']} ({m['pct_correo']}%), "
              f"Acceso={m['con_acceso']} ({m['pct_acceso']}%)")

    # 7. Generar reportes
    print("\n📄 Generando reportes...")
    generar_excel_cruce(df_triada, OUTPUTS_DIR / NOMBRE_EXCEL_CRUCE)
    generar_excel_analisis(resumen, PERIODOS_ACCESO, OUTPUTS_DIR / NOMBRE_EXCEL_ANALISIS, fecha_ref)
    generar_pdf(df_triada, resumen, PERIODOS_ACCESO, OUTPUTS_DIR / nombre_pdf(fecha_ref), fecha_ref)
    generar_excel_dudosos(df_triada, OUTPUTS_DIR / NOMBRE_DUDOSOS)

    print("\n" + "=" * 60)
    print("  ✅ Proceso completado exitosamente")
    print(f"  Archivos generados en: {OUTPUTS_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
