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
    "curp_rrhh": "CURP",
    "ruta_referencia": "Ruta (referencia)",
    "centro_referencia": "Centro (referencia)",
    "metodo_cruce_rrhh": "Método de cruce RRHH",
    "es_titular_estructura": "Titular estructura",
    "puesto_estructura": "Puesto estructura",
    "adscripcion_estructura": "Adscripción estructura",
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
    "sin_match": "Sin cruce",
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
    for col in (
        "en_gw", "vacante", "tiene_correo", "ha_accedido",
        "area_con_nombre_persona", "en_catalogo_v5", "nominal_en_catalogo_v5",
        "es_titular_estructura", "en_gw", "nombre_incompleto", "posible_homonimo",
        "ausente_gw", "titular_varios_renglones_v5",
    ):
        if col in out.columns and out[col].dtype != object:
            out[col] = out[col].map({True: "Sí", False: "No"})
    return out
