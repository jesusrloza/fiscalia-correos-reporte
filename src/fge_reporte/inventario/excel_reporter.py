"""Excel del inventario 1:1 de cuentas Google Workspace."""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font

from src.fge_reporte.common.excel_theme import COLOR_AZUL_FGE, FONT_TITLE, escribir_df
from src.fge_reporte.core.i18n_columnas import aplicar_booleanos_es, traducir_columnas, traducir_metodo_cruce
from src.fge_reporte.inventario.multiples import COLS_MULTIPLES, agrupar_multiples_correos

COLS_INVENTARIO = [
    "email",
    "first_name",
    "last_name",
    "creation_time",
    "last_sign_in",
    "gw_status",
    "org_unit_path",
    "department",
    "clasificacion",
    "confianza",
    "regla",
    "tipo_nombre_gw",
    "area_con_nombre_persona",
    "en_catalogo_v5",
    "unidades_v5",
    "ids_organigrama_v5",
    "nominal_en_catalogo_v5",
    "puesto",
    "adscripcion",
    "categoria",
    "curp_rrhh",
    "ruta_referencia",
    "centro_referencia",
    "metodo_cruce_rrhh",
    "es_titular_estructura",
    "puesto_estructura",
    "adscripcion_estructura",
]

COLUMNAS_INVENTARIO_ES = {
    "email": "Correo",
    "first_name": "Nombre",
    "last_name": "Apellidos",
    "creation_time": "Fecha de creación",
    "last_sign_in": "Último acceso",
    "gw_status": "Status GW",
    "org_unit_path": "OU",
    "department": "Department",
    "clasificacion": "Clasificación",
    "confianza": "Confianza",
    "regla": "Regla",
    "tipo_nombre_gw": "Tipo de nombre GW",
    "area_con_nombre_persona": "Área con nombre de persona",
    "en_catalogo_v5": "En catálogo v5",
    "unidades_v5": "Unidades v5",
    "ids_organigrama_v5": "IDs organigrama v5",
    "nominal_en_catalogo_v5": "Nominal en catálogo v5",
    "puesto": "Puesto",
    "adscripcion": "Adscripción",
    "categoria": "Categoría",
    "curp_rrhh": "CURP",
    "ruta_referencia": "Ruta (referencia)",
    "centro_referencia": "Centro (referencia)",
    "metodo_cruce_rrhh": "Método de cruce RRHH",
    "es_titular_estructura": "Titular estructura",
    "puesto_estructura": "Puesto estructura",
    "adscripcion_estructura": "Adscripción estructura",
}

_BOOL_COLS = (
    "area_con_nombre_persona",
    "en_catalogo_v5",
    "nominal_en_catalogo_v5",
    "es_titular_estructura",
)

COLUMNAS_MULTIPLES_ES = {
    "persona": "Persona",
    "email": "Correo",
    "clasificacion": "Clasificación",
    "gw_status": "Status GW",
    "en_gw": "En GW",
    "en_catalogo_v5": "En catálogo v5",
    "unidades_v5": "Unidades v5",
    "ids_organigrama_v5": "IDs organigrama v5",
    "origen_vinculo": "Origen del vínculo",
    "correos_persona": "Correos de la persona",
    "cantidad": "Cantidad",
    "nombre_incompleto": "Nombre incompleto",
    "posible_homonimo": "Posible homónimo",
    "ausente_gw": "Ausente en GW",
    "titular_varios_renglones_v5": "Titular en varios renglones v5",
}

_BOOL_MULTIPLES = (
    "en_gw",
    "en_catalogo_v5",
    "nombre_incompleto",
    "posible_homonimo",
    "ausente_gw",
    "titular_varios_renglones_v5",
)


def _exportar(df: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in COLS_INVENTARIO if c in df.columns]
    out = df[cols].copy()
    if "metodo_cruce_rrhh" in out.columns:
        out["metodo_cruce_rrhh"] = out["metodo_cruce_rrhh"].map(
            lambda v: traducir_metodo_cruce(v) if pd.notna(v) else v
        )
    out = aplicar_booleanos_es(out)
    for col in _BOOL_COLS:
        if col in out.columns:
            out[col] = out[col].map({True: "Sí", False: "No", "Sí": "Sí", "No": "No"}).fillna(out[col])
    return traducir_columnas(out, extra=COLUMNAS_INVENTARIO_ES)


def _resumen(df: pd.DataFrame) -> list[tuple[str, object]]:
    total = len(df)
    filas = [
        ("Total cuentas GW", total),
        ("Área", int((df["clasificacion"] == "area").sum()) if total else 0),
        ("Nominal", int((df["clasificacion"] == "nominal").sum()) if total else 0),
        ("Dudoso", int((df["clasificacion"] == "dudoso").sum()) if total else 0),
        (
            "Área con nombre de persona",
            int(df["area_con_nombre_persona"].astype(bool).sum()) if total else 0,
        ),
        ("En catálogo v5", int(df["en_catalogo_v5"].astype(bool).sum()) if total else 0),
        (
            "Nominal en catálogo v5",
            int(df["nominal_en_catalogo_v5"].astype(bool).sum()) if total else 0,
        ),
    ]
    if "gw_status" in df.columns and total:
        for status, n in df["gw_status"].fillna("(vacío)").astype(str).value_counts().items():
            filas.append((f"Status GW: {status}", int(n)))
    if "metodo_cruce_rrhh" in df.columns and total:
        con_cruce = int((df["metodo_cruce_rrhh"] != "sin_cruce").sum())
        filas.append(("Cruce RRHH exacto", con_cruce))
        filas.append(("Sin cruce RRHH", total - con_cruce))
    return filas


def _exportar_multiples(df: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in COLS_MULTIPLES if c in df.columns]
    out = df[cols].copy() if cols else pd.DataFrame(columns=COLS_MULTIPLES)
    out = aplicar_booleanos_es(out)
    for col in _BOOL_MULTIPLES:
        if col in out.columns:
            out[col] = out[col].map({True: "Sí", False: "No", "Sí": "Sí", "No": "No"}).fillna(out[col])
    return traducir_columnas(out, extra=COLUMNAS_MULTIPLES_ES)


def _resumen_multiples(df_multiples: pd.DataFrame) -> list[tuple[str, object]]:
    if df_multiples is None or df_multiples.empty:
        return [
            ("Personas con más de un correo", 0),
            ("Correos en PersonaVariosCorreos", 0),
        ]
    n_personas = int(df_multiples["persona"].nunique())
    filas = [
        ("Personas con más de un correo", n_personas),
        ("Correos en PersonaVariosCorreos", len(df_multiples)),
    ]
    if n_personas:
        por_persona = df_multiples.drop_duplicates("persona")
        filas.append(
            ("Personas con nombre incompleto", int(por_persona["nombre_incompleto"].astype(bool).sum()))
        )
        filas.append(
            ("Personas posible homónimo", int(por_persona["posible_homonimo"].astype(bool).sum()))
        )
        filas.append(
            ("Correos ausentes en GW", int(df_multiples["ausente_gw"].astype(bool).sum()))
        )
        filas.append(
            (
                "Personas titular en varios renglones v5",
                int(por_persona["titular_varios_renglones_v5"].astype(bool).sum()),
            )
        )
    return filas


def generar_excel_inventario(
    df: pd.DataFrame,
    ruta_salida: Path,
    df_unidades: pd.DataFrame | None = None,
    df_multiples: pd.DataFrame | None = None,
) -> Path:
    ruta_salida = Path(ruta_salida)
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)

    if df_multiples is None:
        df_multiples = agrupar_multiples_correos(df, df_unidades)

    export = _exportar(df)
    wb = Workbook()

    ws = wb.active
    ws.title = "Inventario"
    escribir_df(ws, export)

    ws_area = wb.create_sheet("AreaNombrePersona")
    mask_area = df["area_con_nombre_persona"].astype(bool) if len(df) else pd.Series(dtype=bool)
    escribir_df(ws_area, _exportar(df[mask_area] if len(df) else df), "C00000")

    ws_dud = wb.create_sheet("Dudosos")
    mask_dud = df["clasificacion"] == "dudoso" if len(df) else pd.Series(dtype=bool)
    escribir_df(ws_dud, _exportar(df[mask_dud] if len(df) else df), "FFC000")

    ws_nom = wb.create_sheet("NominalEnCatalogoV5")
    mask_nom = df["nominal_en_catalogo_v5"].astype(bool) if len(df) else pd.Series(dtype=bool)
    escribir_df(ws_nom, _exportar(df[mask_nom] if len(df) else df), "2E75B6")

    ws_multi = wb.create_sheet("PersonaVariosCorreos")
    escribir_df(ws_multi, _exportar_multiples(df_multiples), "7030A0")

    ws_res = wb.create_sheet("Resumen")
    ws_res.sheet_properties.tabColor = COLOR_AZUL_FGE
    ws_res["A1"] = "Inventario de cuentas Google Workspace — área vs nominal"
    ws_res["A1"].font = FONT_TITLE
    ws_res["A2"] = "Universo: una fila por cada renglón del User Download"
    fila = 4
    for etiqueta, valor in _resumen(df) + _resumen_multiples(df_multiples):
        ws_res.cell(row=fila, column=1, value=etiqueta)
        ws_res.cell(row=fila, column=2, value=valor)
        fila += 1

    wb.save(ruta_salida)
    print(f"  -> Excel inventario GW: {ruta_salida.name}")
    return ruta_salida
