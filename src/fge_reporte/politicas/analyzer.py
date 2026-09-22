"""Motor de reglas de políticas de correo institucional."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from config import INPUTS_DIR, SOLO_ACTIVOS, COLUMNA_ESTATUS, VALOR_ACTIVO, POLITICAS_CORREO_CONFIG
from src.fge_reporte.common.gw_loader import cargar_user_download, preparar_nombres_user_download
from src.fge_reporte.common.text import normalizar_nombre
from src.fge_reporte.estructura.duplicados import duplicados_por_area, duplicados_por_persona
from src.fge_reporte.estructura.loader import agrupar_por_unidad, cargar_estructura_rrhh, filtrar_por_config
from src.fge_reporte.estructura.puesto_config import cargar_config_puestos, normalizar_puesto
from src.fge_reporte.organigrama.email_classifier import (
    clasificar_correo,
    construir_indice_nominales_gw,
)
from src.fge_reporte.triada.rrhh_loader import cargar_rrhh


def cargar_politicas(ruta: str | None = None) -> list[dict]:
    path = Path(ruta or POLITICAS_CORREO_CONFIG)
    if not path.is_absolute():
        path = Path(__file__).resolve().parents[3] / path
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return [r for r in data.get("reglas", []) if r.get("activa", True)]


def _regla_por_id(reglas: list[dict], regla_id: str) -> dict | None:
    return next((r for r in reglas if r["id"] == regla_id), None)


def evaluar_prof_especializado(df_rrhh: pd.DataFrame, df_gw: pd.DataFrame, regla: dict) -> list[dict]:
    categorias = set(regla.get("categorias_excluidas", [3]))
    col_cat = next(
        (
            c
            for c in df_rrhh.columns
            if "categor" in str(c).lower() and not str(c).lower().endswith("_referencia")
        ),
        None,
    )
    col_curp = next((c for c in df_rrhh.columns if "curp" in c.lower()), None)
    if not col_cat:
        return []

    indice_nominales = construir_indice_nominales_gw(df_gw)
    infractores = []

    subset = df_rrhh[pd.to_numeric(df_rrhh[col_cat], errors="coerce").isin(categorias)]
    for _, row in subset.iterrows():
        nombre_norm = normalizar_nombre(
            f"{row.get('Nombre', row.get('Nombres', ''))} {row.get('Paterno', row.get('Ap. Paterno', ''))} {row.get('Materno', row.get('Ap. Materno', ''))}"
        )
        for _, gw_row in df_gw.iterrows():
            if gw_row.get("nombre_norm_gw") != nombre_norm and nombre_norm:
                continue
            email = str(gw_row.get("email", ""))
            local = email.split("@")[0] if "@" in email else email
            clasif, _, _ = clasificar_correo(local, indice_nominales, set())
            if clasif == "nominal":
                infractores.append({
                    "regla_id": regla["id"],
                    "descripcion": regla["descripcion"],
                    "severidad": regla.get("severidad", "alta"),
                    "persona": gw_row.get("nombre_completo_gw", nombre_norm),
                    "identificador": row.get(col_curp, "") if col_curp else "",
                    "correos": email,
                    "unidad": "",
                    "evidencia": f"Categoría {row.get(col_cat)} con correo nominal en GW",
                })
                break
    return infractores


def evaluar_max_nominal(df_gw: pd.DataFrame, df_rrhh: pd.DataFrame, regla: dict) -> list[dict]:
    try:
        df_est = cargar_estructura_rrhh(INPUTS_DIR)
        dup = duplicados_por_persona(df_est, df_gw)
    except FileNotFoundError:
        dup = pd.DataFrame()
        if "nombre_norm_gw" in df_gw.columns:
            grupos = df_gw.groupby("nombre_norm_gw")["email"].apply(list).reset_index()
            rows = []
            for _, g in grupos.iterrows():
                emails = [e for e in g["email"] if e and "@" in str(e)]
                if len(set(emails)) > 1:
                    rows.append({
                        "nombre_completo": g["nombre_norm_gw"],
                        "curp": "",
                        "correos": "; ".join(dict.fromkeys(emails)),
                        "cantidad": len(dict.fromkeys(emails)),
                    })
            dup = pd.DataFrame(rows)

    if dup.empty:
        return []
    out = []
    for _, row in dup.iterrows():
        out.append({
            "regla_id": regla["id"],
            "descripcion": regla["descripcion"],
            "severidad": regla.get("severidad", "media"),
            "persona": row.get("nombre_completo", ""),
            "identificador": row.get("curp", ""),
            "correos": row.get("correos", ""),
            "unidad": row.get("centro", ""),
            "evidencia": f"{row.get('cantidad', 2)} correos nominales detectados",
        })
    return out


def evaluar_max_area_unidad(df_gw: pd.DataFrame, df_unidades: pd.DataFrame, regla: dict) -> list[dict]:
    dup = duplicados_por_area(df_gw, df_unidades)
    if dup.empty:
        return []
    out = []
    for _, row in dup.iterrows():
        out.append({
            "regla_id": regla["id"],
            "descripcion": regla["descripcion"],
            "severidad": regla.get("severidad", "media"),
            "persona": "",
            "identificador": "",
            "correos": row.get("correos_area", ""),
            "unidad": row.get("centro", ""),
            "evidencia": f"{row.get('cantidad', 2)} correos de área para la misma unidad",
        })
    return out


def evaluar_titular_area_nominal(df_estructura: pd.DataFrame, df_gw: pd.DataFrame, regla: dict) -> list[dict]:
    puestos_cfg = {normalizar_puesto(p) for p in regla.get("puestos", [])}
    if not puestos_cfg:
        return []

    indice_nominales = construir_indice_nominales_gw(df_gw)
    config = cargar_config_puestos()
    df_filtrado = filtrar_por_config(df_estructura, config)
    df_unidades = agrupar_por_unidad(df_filtrado)
    df_unidades = df_unidades[df_unidades["puesto_canonico"].isin(puestos_cfg)]

    infractores = []
    for _, row in df_unidades.iterrows():
        if row.get("vacante"):
            continue
        centro = str(row.get("centro", ""))
        tokens = {normalizar_nombre(centro)} if centro else set()
        nombre_tit = normalizar_nombre(str(row.get("nombre_completo", "")))

        tiene_nominal = False
        tiene_area = False
        correos_nom = []
        correos_area = []

        for _, gw_row in df_gw.iterrows():
            email = str(gw_row.get("email", "")).lower()
            if not email or "@" not in email:
                continue
            local = email.split("@")[0]
            clasif, _, _ = clasificar_correo(local, indice_nominales, tokens)
            if clasif == "nominal" and gw_row.get("nombre_norm_gw") == nombre_tit:
                tiene_nominal = True
                correos_nom.append(email)
            elif clasif == "area":
                dept = str(gw_row.get("department", "") or "").lower()
                if centro.lower() in dept or normalizar_nombre(centro) in normalizar_nombre(dept):
                    tiene_area = True
                    correos_area.append(email)

        if not (tiene_nominal and tiene_area):
            falta = []
            if not tiene_nominal:
                falta.append("nominal")
            if not tiene_area:
                falta.append("área")
            infractores.append({
                "regla_id": regla["id"],
                "descripcion": regla["descripcion"],
                "severidad": regla.get("severidad", "alta"),
                "persona": row.get("nombre_completo", ""),
                "identificador": row.get("curp", ""),
                "correos": "; ".join(correos_nom + correos_area),
                "unidad": centro,
                "evidencia": f"Falta correo: {', '.join(falta)}",
            })
    return infractores


def evaluar_todas(reglas: list[dict] | None = None) -> pd.DataFrame:
    reglas = reglas or cargar_politicas()
    df_gw = preparar_nombres_user_download(cargar_user_download(INPUTS_DIR, None))
    df_rrhh = cargar_rrhh(INPUTS_DIR, None, None)
    if SOLO_ACTIVOS and COLUMNA_ESTATUS in df_rrhh.columns:
        df_rrhh = df_rrhh[df_rrhh[COLUMNA_ESTATUS].astype(str).str.strip().str.lower() == VALOR_ACTIVO.lower()]

    try:
        df_estructura = cargar_estructura_rrhh(INPUTS_DIR)
        df_unidades = agrupar_por_unidad(filtrar_por_config(df_estructura, cargar_config_puestos()))
    except FileNotFoundError:
        df_estructura = pd.DataFrame()
        df_unidades = pd.DataFrame()

    registros: list[dict] = []
    for regla in reglas:
        rid = regla["id"]
        if rid == "prof_especializado_con_correo":
            registros.extend(evaluar_prof_especializado(df_rrhh, df_gw, regla))
        elif rid == "max_un_correo_nominal":
            registros.extend(evaluar_max_nominal(df_gw, df_rrhh, regla))
        elif rid == "max_un_correo_area_por_unidad":
            if not df_unidades.empty:
                registros.extend(evaluar_max_area_unidad(df_gw, df_unidades, regla))
        elif rid == "titular_requiere_area_y_nominal":
            if not df_estructura.empty:
                registros.extend(evaluar_titular_area_nominal(df_estructura, df_gw, regla))

    if not registros:
        return pd.DataFrame(columns=[
            "regla_id", "descripcion", "severidad", "persona", "identificador",
            "unidad", "correos", "evidencia",
        ])
    return pd.DataFrame(registros)
