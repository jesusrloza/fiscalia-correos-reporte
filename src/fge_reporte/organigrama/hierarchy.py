"""Resolución de unidad efectiva en el organigrama."""
import pandas as pd

from config import ORGANIGRAMA_NIVEL


def es_contador(valor) -> bool:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return False
    s = str(valor).strip()
    if not s or s.lower() == "nan":
        return False
    return s.isdigit()


def es_unidad_valida(valor) -> bool:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return False
    s = str(valor).strip()
    return bool(s) and s.lower() != "nan" and not es_contador(valor)


_CADENAS_FALLBACK = {
    "UF": ("unidad_final", "unidad_informante", "unidad_ejecutora", "unidad_responsable"),
    "UI": ("unidad_informante", "unidad_ejecutora", "unidad_responsable"),
    "UE": ("unidad_ejecutora", "unidad_responsable"),
    "UR": ("unidad_responsable",),
}

_ETIQUETAS_NIVEL = {
    "unidad_final": "UF",
    "unidad_informante": "UI",
    "unidad_ejecutora": "UE",
    "unidad_responsable": "UR",
}


def resolver_unidad_efectiva(row, nivel: str | None = None) -> tuple[str, str]:
    nivel = (nivel or ORGANIGRAMA_NIVEL).upper()
    cadena = _CADENAS_FALLBACK.get(nivel, _CADENAS_FALLBACK["UI"])

    for columna in cadena:
        if es_unidad_valida(row.get(columna)):
            return str(row[columna]).strip(), _ETIQUETAS_NIVEL[columna]

    ur = row.get("unidad_responsable")
    if ur is not None and not (isinstance(ur, float) and pd.isna(ur)):
        return str(ur).strip(), "UR"
    return "", "UR"


_NIVELES_HASTA = {
    "UR": {"UR"},
    "UE": {"UR", "UE"},
    "UI": {"UR", "UE", "UI"},
    "UF": {"UR", "UE", "UI", "UF"},
}

_ETIQUETAS_AMBITO = {
    "UR": "Unidad Responsable",
    "UE": "Unidad Ejecutora y niveles superiores (UR, UE)",
    "UI": "Unidad Informante y niveles superiores (UR, UE, UI)",
    "UF": "Unidad Final y todos los niveles jerárquicos",
}


def filtrar_universo_nivel(df: pd.DataFrame, nivel_config: str) -> pd.DataFrame:
    nivel_config = nivel_config.upper()
    permitidos = _NIVELES_HASTA.get(nivel_config, _NIVELES_HASTA["UI"])
    if "nivel_renglon" not in df.columns:
        return df.copy()
    return df[df["nivel_renglon"].isin(permitidos)].copy()


def etiqueta_ambito_nivel(nivel_config: str) -> str:
    return _ETIQUETAS_AMBITO.get(nivel_config.upper(), _ETIQUETAS_AMBITO["UI"])


def enriquecer_unidades(df: pd.DataFrame, nivel: str | None = None) -> pd.DataFrame:
    df = df.copy()
    df["unidad_responsable"] = df["unidad_responsable"].ffill()

    efectivas = df.apply(lambda row: resolver_unidad_efectiva(row, nivel), axis=1, result_type="expand")
    df["unidad_efectiva"] = efectivas[0]
    df["nivel"] = efectivas[1]
    return df
