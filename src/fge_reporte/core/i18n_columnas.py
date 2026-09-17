"""Etiquetas en español para columnas exportadas a Excel."""
from __future__ import annotations

import pandas as pd

COLUMNAS_ES = {
    "crosswalk_estado": "Estado del cruce",
    "crosswalk_score": "Similitud del cruce",
    "estado_cruce": "Estado del cruce",
    "similitud_cruce": "Similitud del cruce",
    "metodo_cruce": "Método de cruce",
    "match_tipo": "Calidad del cruce",
    "match_method": "Método de cruce",
    "en_gw": "En Google",
    "centro": "Centro",
    "adscripcion": "Adscripción",
    "adscripcion_larga": "Adscripción (ruta)",
    "localidad": "Localidad",
    "puesto": "Puesto",
    "puesto_canonico": "Puesto canónico",
    "categoria": "Categoría",
    "nombre_completo": "Titular",
    "curp": "CURP",
    "vacante": "Vacante",
    "correo_propuesto": "Correo propuesto",
    "correos_organigrama": "Correos organigrama",
    "unidad_organigrama": "Unidad organigrama",
    "clasificacion_propuesta": "Clasificación",
    "correo_gw_referencia": "Correo GW referencia",
    "correos_area_gw": "Correos área en GW",
    "org_unit_path_sugerido": "Org Unit Path sugerido",
    "estado": "Estado",
}

ESTADO_CRUCE_ES = {
    "exacto": "exacto",
    "fuzzy": "aproximado",
    "sin_match": "sin_cruce",
    "sin_cruce": "sin_cruce",
}

CALIDAD_CRUCE_ES = {
    "seguro": "Seguro",
    "dudoso": "Dudoso",
    "sin_match": "Sin cruce",
}

METODO_CRUCE_ES = {
    "curp": "CURP exacto",
    "curp_exacto": "CURP exacto",
    "nombre_exacto": "Nombre exacto",
    "nombre": "Nombre exacto",
    "fuzzy": "Fuzzy",
    "org": "Contexto org",
    "sin_cruce": "Sin cruce",
}


def traducir_columnas(df: pd.DataFrame, extra: dict | None = None) -> pd.DataFrame:
    mapping = {**COLUMNAS_ES, **(extra or {})}
    cols = {c: mapping[c] for c in df.columns if c in mapping}
    out = df.rename(columns=cols)
    return out


def traducir_estado_cruce(valor: str) -> str:
    return ESTADO_CRUCE_ES.get(str(valor), str(valor))


def traducir_calidad_cruce(valor: str) -> str:
    return CALIDAD_CRUCE_ES.get(str(valor), str(valor))


def traducir_metodo_cruce(valor: str) -> str:
    return METODO_CRUCE_ES.get(str(valor), str(valor))


def aplicar_booleanos_es(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        if out[col].dtype == bool:
            out[col] = out[col].map({True: "Sí", False: "No"})
    for col in ("en_gw", "vacante", "tiene_correo", "ha_accedido"):
        if col in out.columns and out[col].dtype != object:
            out[col] = out[col].map({True: "Sí", False: "No"})
    return out
