"""Reportes de duplicidad de correos en estructura (Fase 2)."""
from pathlib import Path

import pandas as pd

from config import (
    DOMINIOS_INSTITUCIONALES,
    NOMBRE_EXCEL_AREA_Y_NOMINAL,
    NOMBRE_EXCEL_DUPLICADOS_AREA,
    NOMBRE_EXCEL_DUPLICADOS_PERSONA,
    PATRONES_TRIADA,
    UMBRAL_APELLIDO,
    UMBRAL_DUDOSO,
    UMBRAL_MATCHING,
)
from src.fge_reporte.common.text import normalizar_token
from src.fge_reporte.organigrama.email_classifier import (
    clasificar_correo,
    construir_indice_nominales_gw,
)
from src.fge_reporte.triada.classifier import clasificar_triada
from src.fge_reporte.triada.matcher import realizar_matching
from src.fge_reporte.estructura.excel_reporter import _escribir_df
from openpyxl import Workbook


def _es_institucional(email: str) -> bool:
    if not email or "@" not in email:
        return False
    dominio = email.split("@", 1)[1].lower()
    return any(dominio == d or dominio.endswith("." + d) for d in DOMINIOS_INSTITUCIONALES)


def _filtrar_triada_gw(df_gw: pd.DataFrame) -> pd.DataFrame:
    if "employee_title" in df_gw.columns:
        col = "employee_title"
    elif "department" in df_gw.columns:
        col = "department"
    else:
        return df_gw

    def es_triada(val):
        if not isinstance(val, str):
            return False
        tipo = clasificar_triada(val, PATRONES_TRIADA, [])
        return tipo is not None

    mask = ~df_gw[col].apply(es_triada)
    return df_gw[mask].copy()


def duplicados_por_area(df_gw: pd.DataFrame, df_unidades: pd.DataFrame) -> pd.DataFrame:
    indice_nominales = construir_indice_nominales_gw(df_gw)
    registros = []

    for _, row in df_unidades.iterrows():
        centro = str(row.get("centro", ""))
        adscripcion = str(row.get("adscripcion", ""))
        tokens = set()
        for texto in (centro, adscripcion):
            norm = normalizar_token(texto)
            if len(norm) >= 4:
                tokens.add(norm)

        correos_area = []
        for _, gw_row in df_gw.iterrows():
            email = str(gw_row.get("email", "")).lower()
            if not _es_institucional(email):
                continue
            local = email.split("@")[0]
            clasif, _, _ = clasificar_correo(local, indice_nominales, tokens)
            if clasif != "area":
                continue
            texto_gw = normalizar_token(f"{local} {gw_row.get('department', '')} {gw_row.get('org_unit_path', '')}")
            if tokens and any(t in texto_gw for t in tokens):
                correos_area.append(email)

        if len(correos_area) > 1:
            registros.append({
                "centro": centro,
                "adscripcion": adscripcion,
                "puesto": row.get("puesto_canonico"),
                "titular": row.get("nombre_completo"),
                "correos_area": "; ".join(dict.fromkeys(correos_area)),
                "cantidad": len(dict.fromkeys(correos_area)),
            })

    return pd.DataFrame(registros)


def duplicados_por_persona(df_estructura: pd.DataFrame, df_gw: pd.DataFrame) -> pd.DataFrame:
    df_match = df_estructura.copy()
    df_match["Nombre"] = df_match["nombre_para_match"]
    df_match = realizar_matching(
        df_match, df_gw,
        umbral_match=UMBRAL_MATCHING,
        umbral_dudoso=UMBRAL_DUDOSO,
        umbral_apellido=UMBRAL_APELLIDO,
    )

    indice_nominales = construir_indice_nominales_gw(df_gw)
    registros = []

    for _, row in df_match.iterrows():
        nombre_norm = row.get("nombre_norm_match", "")
        correos_persona = []
        for _, gw_row in df_gw.iterrows():
            if gw_row.get("nombre_norm_gw") == nombre_norm:
                email = str(gw_row.get("email", "")).lower()
                if _es_institucional(email):
                    correos_persona.append(email)

        if row.get("email"):
            email = str(row["email"]).lower()
            if _es_institucional(email) and email not in correos_persona:
                correos_persona.append(email)

        if len(correos_persona) > 1:
            registros.append({
                "nombre_completo": row.get("nombre_completo"),
                "curp": row.get("curp"),
                "puesto": row.get("puesto_canonico"),
                "centro": row.get("centro"),
                "correos": "; ".join(dict.fromkeys(correos_persona)),
                "cantidad": len(dict.fromkeys(correos_persona)),
            })

    return pd.DataFrame(registros)


def estructura_area_y_nominal(
    df_estructura: pd.DataFrame,
    df_gw: pd.DataFrame,
    df_unidades: pd.DataFrame,
) -> pd.DataFrame:
    indice_nominales = construir_indice_nominales_gw(df_gw)
    df_match = df_estructura.copy()
    df_match["Nombre"] = df_match["nombre_para_match"]
    df_match = realizar_matching(
        df_match, df_gw,
        umbral_match=UMBRAL_MATCHING,
        umbral_dudoso=UMBRAL_DUDOSO,
        umbral_apellido=UMBRAL_APELLIDO,
    )

    registros = []
    for _, row in df_match.iterrows():
        if row.get("match_tipo") != "seguro":
            continue
        email_nominal = row.get("email")
        if not email_nominal or not _es_institucional(str(email_nominal)):
            continue

        centro = str(row.get("centro", ""))
        tokens = set()
        for texto in (centro, str(row.get("adscripcion", ""))):
            norm = normalizar_token(texto)
            if len(norm) >= 4:
                tokens.add(norm)

        correos_area = []
        for _, gw_row in df_gw.iterrows():
            email = str(gw_row.get("email", "")).lower()
            if not _es_institucional(email):
                continue
            local = email.split("@")[0]
            clasif, _, _ = clasificar_correo(local, indice_nominales, tokens)
            if clasif == "area" and tokens:
                texto_gw = normalizar_token(f"{local} {gw_row.get('department', '')}")
                if any(t in texto_gw for t in tokens):
                    correos_area.append(email)

        if correos_area:
            registros.append({
                "nombre_completo": row.get("nombre_completo"),
                "puesto": row.get("puesto_canonico"),
                "centro": centro,
                "correo_nominal": email_nominal,
                "correos_area": "; ".join(dict.fromkeys(correos_area)),
            })

    return pd.DataFrame(registros)


def _guardar_excel(df: pd.DataFrame, ruta: Path, titulo: str, color: str = "C00000"):
    wb = Workbook()
    ws = wb.active
    ws.title = titulo[:31]
    _escribir_df(ws, df if not df.empty else pd.DataFrame(columns=["sin_datos"]), color)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ruta)
    print(f"  -> {ruta.name}")


def generar_reportes_duplicados(
    df_estructura: pd.DataFrame,
    df_unidades: pd.DataFrame,
    df_gw: pd.DataFrame,
    output_dir: Path,
    excluir_triada: bool = False,
):
    gw = _filtrar_triada_gw(df_gw) if excluir_triada else df_gw
    if excluir_triada:
        print(f"  -> GW filtrado (sin triada): {len(gw)} usuarios")

    df_dup_area = duplicados_por_area(gw, df_unidades)
    df_dup_persona = duplicados_por_persona(df_estructura, gw)
    df_mixto = estructura_area_y_nominal(df_estructura, gw, df_unidades)

    _guardar_excel(df_dup_area, output_dir / NOMBRE_EXCEL_DUPLICADOS_AREA, "DuplicadosArea")
    _guardar_excel(df_dup_persona, output_dir / NOMBRE_EXCEL_DUPLICADOS_PERSONA, "DuplicadosPersona")
    _guardar_excel(df_mixto, output_dir / NOMBRE_EXCEL_AREA_Y_NOMINAL, "AreaYNominal", "ED7D31")
