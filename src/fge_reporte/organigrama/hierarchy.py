"""Resolución de unidad efectiva en el organigrama."""
import pandas as pd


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


def resolver_unidad_efectiva(row) -> tuple[str, str]:
    if es_unidad_valida(row.get("unidad_informante")):
        return str(row["unidad_informante"]).strip(), "UI"
    if es_unidad_valida(row.get("unidad_ejecutora")):
        return str(row["unidad_ejecutora"]).strip(), "UE"
    return str(row["unidad_responsable"]).strip(), "UR"


def enriquecer_unidades(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["unidad_responsable"] = df["unidad_responsable"].ffill()

    efectivas = df.apply(resolver_unidad_efectiva, axis=1, result_type="expand")
    df["unidad_efectiva"] = efectivas[0]
    df["nivel"] = efectivas[1]
    return df
