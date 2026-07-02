"""Análisis de embudo de adopción de correos."""
import pandas as pd
from datetime import datetime
from dateutil import parser as date_parser


def parsear_fecha(valor) -> datetime | None:
    if pd.isna(valor) or not isinstance(valor, str):
        if isinstance(valor, datetime):
            return valor
        return None
    valor = valor.strip()
    if valor.lower() in ("never logged in", "nunca", "", "nan"):
        return None
    try:
        return date_parser.parse(valor)
    except (ValueError, TypeError):
        return None


def clasificar_periodo(dias: float | None, periodos: list[tuple]) -> str:
    if dias is None or pd.isna(dias):
        return "Sin acceso"
    for etiqueta, limite in periodos:
        if limite is None:
            return etiqueta
        if dias <= limite:
            return etiqueta
    return periodos[-1][0]


def analizar_embudo(
    df: pd.DataFrame,
    fecha_ref: datetime,
    periodos: list[tuple],
    col_email: str = "email",
    col_sign_in: str = "last_sign_in",
) -> pd.DataFrame:
    df = df.copy()
    df["fecha_ultimo_acceso"] = df[col_sign_in].apply(parsear_fecha)
    df["dias_desde_acceso"] = df["fecha_ultimo_acceso"].apply(
        lambda x: (fecha_ref - x).total_seconds() / 86400 if x else None
    )
    df["periodo_acceso"] = df["dias_desde_acceso"].apply(
        lambda d: clasificar_periodo(d, periodos)
    )
    df["tiene_correo"] = df[col_email].notna() & (df[col_email].astype(str).str.strip() != "")
    df["ha_accedido"] = df["fecha_ultimo_acceso"].notna()
    return df


def calcular_metricas_embudo(df: pd.DataFrame, periodos: list[tuple]) -> dict:
    total = len(df)
    con_correo = int(df["tiene_correo"].sum())
    con_acceso = int(df["ha_accedido"].sum())
    df_acceso = df[df["ha_accedido"]]
    desglose = {
        etiqueta: int((df_acceso["periodo_acceso"] == etiqueta).sum())
        for etiqueta, _ in periodos
    }
    return {
        "total": int(total),
        "con_correo": con_correo,
        "pct_correo": round(con_correo / total * 100, 1) if total else 0,
        "con_acceso": con_acceso,
        "pct_acceso": round(con_acceso / total * 100, 1) if total else 0,
        "pct_acceso_de_correo": round(con_acceso / con_correo * 100, 1) if con_correo else 0,
        "desglose_temporal": desglose,
    }
