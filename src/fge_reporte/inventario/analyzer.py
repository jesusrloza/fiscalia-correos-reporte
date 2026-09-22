"""Inventario de cuentas GW: clasificación, catálogo v5 y cruce RRHH exacto."""
from __future__ import annotations

import pandas as pd

from src.fge_reporte.common.text import normalizar_nombre
from src.fge_reporte.organigrama.email_classifier import (
    clasificar_correo,
    clasificar_display_name,
    construir_indice_nominales_gw,
    tokens_unidad_organigrama,
)
from src.fge_reporte.organigrama.email_parser import expandir_correos


def _curp_valido(valor) -> bool:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return False
    s = str(valor).strip().upper()
    return len(s) == 18 and s.isalnum()


def _texto(valor) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return ""
    texto = str(valor).strip()
    return "" if texto.lower() in ("nan", "none") else texto


def _nombres_norm_fila_rrhh(row: pd.Series) -> set[str]:
    nombres: set[str] = set()
    for col in ("Nombre", "nombre_completo", "nombre_para_match"):
        n = normalizar_nombre(_texto(row.get(col)))
        if n:
            nombres.add(n)

    given = _texto(row.get("nombre")) or _texto(row.get("nombres")) or _texto(row.get("Nombres"))
    paterno = _texto(row.get("paterno")) or _texto(row.get("Paterno"))
    materno = _texto(row.get("materno")) or _texto(row.get("Materno"))
    if given or paterno or materno:
        nombres.add(normalizar_nombre(f"{given} {paterno} {materno}"))
        nombres.add(normalizar_nombre(f"{paterno} {materno} {given}"))
    return {n for n in nombres if n}


def _campo_rrhh(row: pd.Series, *claves: str):
    for c in claves:
        if c in row.index:
            val = row.get(c)
            if _texto(val):
                return val
    return None


def _indice_unico(pares: list[tuple[str, dict]]) -> dict[str, dict | None]:
    buckets: dict[str, list[dict]] = {}
    for clave, registro in pares:
        if not clave:
            continue
        buckets.setdefault(clave, []).append(registro)
    return {k: (rows[0] if len(rows) == 1 else None) for k, rows in buckets.items()}


def _registro_personal(row: pd.Series) -> dict:
    return {
        "puesto": _campo_rrhh(row, "puesto", "Puesto"),
        "adscripcion": _campo_rrhh(row, "adscripcion", "Área", "area"),
        "categoria": _campo_rrhh(row, "categoria", "Categoría"),
        "curp_rrhh": _texto(_campo_rrhh(row, "CURP", "curp")).upper() or None,
        "ruta_referencia": _campo_rrhh(row, "ruta_referencia"),
        "centro_referencia": _campo_rrhh(row, "centro_referencia"),
    }


def _registro_estructura(row: pd.Series) -> dict:
    return {
        "es_titular_estructura": True,
        "puesto_estructura": _campo_rrhh(row, "puesto"),
        "adscripcion_estructura": _campo_rrhh(row, "adscripcion"),
    }


def _construir_indices_rrhh(df: pd.DataFrame | None, factory) -> tuple[dict, dict]:
    if df is None or df.empty:
        return {}, {}
    pares_curp: list[tuple[str, dict]] = []
    pares_nombre: list[tuple[str, dict]] = []
    for _, row in df.iterrows():
        if row.get("vacante") is True:
            continue
        registro = factory(row)
        curp = _texto(_campo_rrhh(row, "CURP", "curp")).upper()
        if _curp_valido(curp):
            pares_curp.append((curp, registro))
        for nombre in _nombres_norm_fila_rrhh(row):
            pares_nombre.append((nombre, registro))
    return _indice_unico(pares_curp), _indice_unico(pares_nombre)


def cruzar_rrhh_exacto(
    df_gw: pd.DataFrame,
    df_rrhh: pd.DataFrame | None = None,
    df_estructura: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Adjunta Puesto/Adscripción por CURP o nombre exacto. Nunca usa fuzzy."""
    idx_curp, idx_nombre = _construir_indices_rrhh(df_rrhh, _registro_personal)
    idx_curp_e, idx_nombre_e = _construir_indices_rrhh(df_estructura, _registro_estructura)

    puestos, adscripciones, categorias, curps, metodos = [], [], [], [], []
    rutas_ref, centros_ref = [], []
    titulares, puestos_e, adscripciones_e = [], [], []

    for _, row in df_gw.iterrows():
        personal = None
        metodo = "sin_cruce"
        gw_curp = _texto(row.get("curp")).upper()
        if _curp_valido(gw_curp) and gw_curp in idx_curp and idx_curp[gw_curp] is not None:
            personal = idx_curp[gw_curp]
            metodo = "curp_exacto"
        else:
            nom = _texto(row.get("nombre_norm_gw")) or normalizar_nombre(
                f"{_texto(row.get('first_name'))} {_texto(row.get('last_name'))}"
            )
            if nom and nom in idx_nombre and idx_nombre[nom] is not None:
                personal = idx_nombre[nom]
                metodo = "nombre_exacto"

        if personal:
            puestos.append(personal.get("puesto"))
            adscripciones.append(personal.get("adscripcion"))
            categorias.append(personal.get("categoria"))
            curps.append(personal.get("curp_rrhh"))
            rutas_ref.append(personal.get("ruta_referencia"))
            centros_ref.append(personal.get("centro_referencia"))
        else:
            puestos.append(None)
            adscripciones.append(None)
            categorias.append(None)
            curps.append(None)
            rutas_ref.append(None)
            centros_ref.append(None)
        metodos.append(metodo)

        estructura = None
        if _curp_valido(gw_curp) and gw_curp in idx_curp_e and idx_curp_e[gw_curp] is not None:
            estructura = idx_curp_e[gw_curp]
        else:
            nom = _texto(row.get("nombre_norm_gw")) or normalizar_nombre(
                f"{_texto(row.get('first_name'))} {_texto(row.get('last_name'))}"
            )
            if nom and nom in idx_nombre_e and idx_nombre_e[nom] is not None:
                estructura = idx_nombre_e[nom]

        if estructura:
            titulares.append(True)
            puestos_e.append(estructura.get("puesto_estructura"))
            adscripciones_e.append(estructura.get("adscripcion_estructura"))
        else:
            titulares.append(False)
            puestos_e.append(None)
            adscripciones_e.append(None)

    out = df_gw.copy()
    out["puesto"] = puestos
    out["adscripcion"] = adscripciones
    out["categoria"] = categorias
    out["curp_rrhh"] = curps
    out["ruta_referencia"] = rutas_ref
    out["centro_referencia"] = centros_ref
    out["metodo_cruce_rrhh"] = metodos
    out["es_titular_estructura"] = titulares
    out["puesto_estructura"] = puestos_e
    out["adscripcion_estructura"] = adscripciones_e
    return out


def overlay_catalogo_v5(df_gw: pd.DataFrame, df_unidades: pd.DataFrame) -> pd.DataFrame:
    """Marca qué cuentas GW aparecen en Correos Verificados del v5."""
    vacio = {
        "en_catalogo_v5": False,
        "unidades_v5": None,
        "ids_organigrama_v5": None,
    }
    if df_unidades is None or df_unidades.empty:
        out = df_gw.copy()
        for col, val in vacio.items():
            out[col] = val
        return out

    df_exp = expandir_correos(df_unidades)
    if df_exp.empty or "email" not in df_exp.columns:
        out = df_gw.copy()
        for col, val in vacio.items():
            out[col] = val
        return out

    cols_extra = [c for c in ("id_organigrama",) if c in df_unidades.columns and c not in df_exp.columns]
    if cols_extra:
        df_exp = df_exp.merge(
            df_unidades[["id_renglon", *cols_extra]],
            on="id_renglon",
            how="left",
        )

    agrupado: dict[str, dict] = {}
    for _, row in df_exp.iterrows():
        email = row.get("email")
        if not isinstance(email, str) or not email:
            continue
        email = email.strip().lower()
        bucket = agrupado.setdefault(email, {"unidades": [], "ids": []})
        unidad = _texto(row.get("unidad_efectiva")) or _texto(row.get("unidad_responsable"))
        if unidad and unidad not in bucket["unidades"]:
            bucket["unidades"].append(unidad)
        oid = _texto(row.get("id_organigrama"))
        if oid and oid not in bucket["ids"]:
            bucket["ids"].append(oid)

    en_cat, unidades, ids = [], [], []
    for _, row in df_gw.iterrows():
        email = _texto(row.get("email")).lower()
        hit = agrupado.get(email)
        if hit:
            en_cat.append(True)
            unidades.append("; ".join(hit["unidades"]) if hit["unidades"] else None)
            ids.append("; ".join(hit["ids"]) if hit["ids"] else None)
        else:
            en_cat.append(False)
            unidades.append(None)
            ids.append(None)

    out = df_gw.copy()
    out["en_catalogo_v5"] = en_cat
    out["unidades_v5"] = unidades
    out["ids_organigrama_v5"] = ids
    return out


def construir_inventario(
    df_gw: pd.DataFrame,
    df_unidades: pd.DataFrame,
    df_rrhh: pd.DataFrame | None = None,
    df_estructura: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Una fila por cada renglón de User Download. No filtra ni deduplica."""
    df = df_gw.copy().reset_index(drop=True)
    if "local_part" not in df.columns:
        df["local_part"] = df["email"].astype(str).str.split("@").str[0]
    if "creation_time" not in df.columns:
        df["creation_time"] = pd.NA
    if "gw_status" not in df.columns:
        df["gw_status"] = None
    if "org_unit_path" not in df.columns:
        df["org_unit_path"] = None
    if "department" not in df.columns:
        df["department"] = None

    indice = construir_indice_nominales_gw(df)
    tokens = tokens_unidad_organigrama(df_unidades)

    clasificaciones, confianzas, reglas, tipos_nombre = [], [], [], []
    for _, row in df.iterrows():
        local = _texto(row.get("local_part")).lower()
        clasificacion, confianza, regla = clasificar_correo(local, indice, tokens)
        clasificaciones.append(clasificacion)
        confianzas.append(confianza)
        reglas.append(regla)
        tipos_nombre.append(
            clasificar_display_name(row.get("first_name"), row.get("last_name"), tokens)
        )

    df["clasificacion"] = clasificaciones
    df["confianza"] = confianzas
    df["regla"] = reglas
    df["tipo_nombre_gw"] = tipos_nombre
    df["area_con_nombre_persona"] = (df["clasificacion"] == "area") & (df["tipo_nombre_gw"] == "persona")

    df = overlay_catalogo_v5(df, df_unidades)
    df["nominal_en_catalogo_v5"] = (df["clasificacion"] == "nominal") & df["en_catalogo_v5"].astype(bool)
    df = cruzar_rrhh_exacto(df, df_rrhh, df_estructura)
    return df
