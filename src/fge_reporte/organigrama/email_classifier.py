"""Clasificación de correos nominales vs. correos de área."""
import re

import pandas as pd
from unidecode import unidecode

from config import PALABRAS_CLAVE_CORREO_AREA, SUFIJOS_ROL_NOMINAL
from src.fge_reporte.common.text import normalizar_token


def _tokens_nombre(texto: str) -> list[str]:
    if not isinstance(texto, str):
        return []
    return [unidecode(t).lower() for t in texto.split() if t.strip()]


def construir_variantes_nominales(first_name: str, last_name: str) -> set[str]:
    first = _tokens_nombre(first_name)
    last = _tokens_nombre(last_name)
    if not first or not last:
        return set()

    nombre = first[0]
    ap_paterno = last[0]
    ap_materno = last[1] if len(last) > 1 else ""
    variantes = set()

    if nombre and ap_paterno:
        variantes.add(f"{nombre[0]}{ap_paterno}")
        variantes.add(f"{nombre}.{ap_paterno}")
        if ap_materno:
            variantes.add(f"{nombre}.{ap_paterno}.{ap_materno[0]}")
            variantes.add(f"{nombre[0]}{ap_paterno}{ap_materno[0]}")
        if len(nombre) > 1 and ap_paterno:
            variantes.add(f"{nombre[:2]}{ap_paterno}")

    for suf in SUFIJOS_ROL_NOMINAL:
        variantes.add(f"{nombre[0]}{ap_paterno}{suf}".replace("..", "."))
        variantes.add(f"{nombre}.{ap_paterno}{suf}")

    return {v.strip(".") for v in variantes if v and len(v) >= 4}


def construir_indice_nominales_gw(df_gw: pd.DataFrame) -> dict[str, str]:
    """Mapea variantes nominales esperadas (desde nombre) al email en GW."""
    indice: dict[str, str] = {}
    for _, row in df_gw.iterrows():
        for variante in construir_variantes_nominales(row.get("first_name", ""), row.get("last_name", "")):
            indice.setdefault(variante, row["email"])
    return indice


def tokens_unidad_organigrama(df_unidades: pd.DataFrame) -> set[str]:
    tokens = set()
    for col in ("unidad_efectiva", "unidad_responsable", "unidad_ejecutora", "unidad_informante"):
        if col not in df_unidades.columns:
            continue
        for val in df_unidades[col].dropna().unique():
            norm = normalizar_token(str(val))
            if len(norm) >= 4:
                tokens.add(norm)
            for parte in re.split(r"[\s.]+", unidecode(str(val)).lower()):
                if len(parte) >= 4:
                    tokens.add(parte)
    return tokens


def _tiene_palabra_area(local: str) -> bool:
    return any(p in local for p in PALABRAS_CLAVE_CORREO_AREA)


def _parece_nominal_patron(local: str) -> bool:
    if _tiene_palabra_area(local):
        return False
    partes = local.split(".")
    if len(partes) >= 2:
        if 2 <= len(partes) <= 3 and all(2 <= len(p) <= 12 and p.isalpha() for p in partes):
            return True
        return False
    if re.fullmatch(r"[a-z]{5,9}", local):
        return True
    return False


def clasificar_correo(
    local: str,
    indice_nominales: dict[str, str],
    tokens_unidad: set[str],
) -> tuple[str, str, str]:
    """Retorna (clasificacion, confianza, regla)."""
    if not local:
        return "dudoso", "baja", "sin_local_part"

    if _tiene_palabra_area(local):
        if len(local.split(".")) >= 2 or len(local) >= 10:
            return "area", "alta", "palabra_clave_institucional"

    if local in indice_nominales:
        return "nominal", "alta", "coincide_variante_gw"

    if _parece_nominal_patron(local):
        sufijo_rol = any(local.endswith(s.lstrip(".")) for s in SUFIJOS_ROL_NOMINAL)
        if sufijo_rol:
            return "nominal", "media", "patron_nombre_con_sufijo_rol"
        if len(local.split(".")) >= 2:
            return "nominal", "media", "patron_nombre_apellido"
        return "nominal", "media", "patron_inicial_apellido"

    norm = normalizar_token(local.replace(".", ""))
    for tok in tokens_unidad:
        if len(tok) >= 6 and (norm == tok or local == tok or local.startswith(tok + ".") or local.endswith("." + tok)):
            return "area", "media", "similitud_unidad_organigrama"

    if _tiene_palabra_area(local):
        return "area", "media", "palabra_clave_institucional"

    if len(local) >= 8 and "." not in local and not _parece_nominal_patron(local):
        return "area", "baja", "local_largo_sin_patron_nominal"

    if len(local) >= 10 and "." in local:
        return "area", "baja", "local_largo_segmentado"

    return "dudoso", "baja", "sin_regla_clara"


def clasificar_correos(
    df_correos: pd.DataFrame,
    df_gw: pd.DataFrame,
    df_unidades: pd.DataFrame,
) -> pd.DataFrame:
    indice = construir_indice_nominales_gw(df_gw)
    tokens = tokens_unidad_organigrama(df_unidades)

    df = df_correos.copy()
    clasificaciones, confianzas, reglas = [], [], []
    for _, row in df.iterrows():
        local = row.get("local_part") or ""
        c, conf, regla = clasificar_correo(local, indice, tokens)
        clasificaciones.append(c)
        confianzas.append(conf)
        reglas.append(regla)
    df["clasificacion"] = clasificaciones
    df["confianza"] = confianzas
    df["regla"] = reglas
    return df


def agregar_por_unidad(df_correos_clas: pd.DataFrame) -> pd.DataFrame:
    registros = []
    for id_renglon, grupo in df_correos_clas.groupby("id_renglon"):
        base = grupo.iloc[0]
        area = grupo[grupo["clasificacion"] == "area"]["email"].dropna().tolist()
        nominal = grupo[grupo["clasificacion"] == "nominal"]["email"].dropna().tolist()
        dudoso = grupo[grupo["clasificacion"] == "dudoso"]["email"].dropna().tolist()
        registros.append({
            "id_renglon": id_renglon,
            "unidad_responsable": base["unidad_responsable"],
            "unidad_ejecutora": base["unidad_ejecutora"],
            "unidad_informante": base["unidad_informante"],
            "unidad_efectiva": base["unidad_efectiva"],
            "nivel": base["nivel"],
            "correos_raw": base["correos_raw"],
            "correos_area": "; ".join(area),
            "correos_nominal": "; ".join(nominal),
            "correos_dudoso": "; ".join(dudoso),
            "tiene_correo_area": len(area) > 0,
            "solo_nominal": len(area) == 0 and len(nominal) > 0,
        })
    return pd.DataFrame(registros)
