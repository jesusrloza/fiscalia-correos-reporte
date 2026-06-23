"""Análisis de embudo de adopción de correos."""
import pandas as pd
from datetime import datetime
from dateutil import parser as date_parser


def _parsear_fecha(valor) -> datetime | None:
    """Intenta parsear una fecha de Last Sign In."""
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
    """Clasifica días transcurridos en un período."""
    if dias is None or pd.isna(dias):
        return "Sin acceso"
    for etiqueta, limite in periodos:
        if limite is None:  # último bucket
            return etiqueta
        if dias <= limite:
            return etiqueta
    return periodos[-1][0]


def analizar_embudo(
    df: pd.DataFrame,
    fecha_ref: datetime,
    periodos: list[tuple],
) -> pd.DataFrame:
    """Agrega columnas de análisis temporal al DataFrame.
    
    Columnas agregadas: fecha_ultimo_acceso, dias_desde_acceso, periodo_acceso,
                        tiene_correo, ha_accedido
    """
    df = df.copy()

    # Parsear fechas
    df["fecha_ultimo_acceso"] = df["last_sign_in"].apply(_parsear_fecha)

    # Calcular días desde último acceso
    df["dias_desde_acceso"] = df["fecha_ultimo_acceso"].apply(
        lambda x: (fecha_ref - x).total_seconds() / 86400 if x else None
    )

    # Clasificar período
    df["periodo_acceso"] = df["dias_desde_acceso"].apply(
        lambda d: clasificar_periodo(d, periodos)
    )

    # Banderas
    df["tiene_correo"] = df["email"].notna()
    df["ha_accedido"] = df["fecha_ultimo_acceso"].notna()

    return df


def calcular_metricas_embudo(df: pd.DataFrame, periodos: list[tuple]) -> dict:
    """Calcula métricas del embudo para un grupo de empleados."""
    total = len(df)
    con_correo = df["tiene_correo"].sum()
    con_acceso = df["ha_accedido"].sum()

    # Desglose temporal (solo los que han accedido)
    df_acceso = df[df["ha_accedido"]]
    desglose = {}
    for etiqueta, _ in periodos:
        desglose[etiqueta] = int((df_acceso["periodo_acceso"] == etiqueta).sum())

    return {
        "total": int(total),
        "con_correo": int(con_correo),
        "pct_correo": round(con_correo / total * 100, 1) if total else 0,
        "con_acceso": int(con_acceso),
        "pct_acceso": round(con_acceso / total * 100, 1) if total else 0,
        "pct_acceso_de_correo": round(con_acceso / con_correo * 100, 1) if con_correo else 0,
        "desglose_temporal": desglose,
    }


def generar_resumen(df: pd.DataFrame, periodos: list[tuple]) -> dict:
    """Genera resumen completo: general + por tipo de triada."""
    resumen = {"General": calcular_metricas_embudo(df, periodos)}
    for tipo in sorted(df["tipo_triada"].unique()):
        resumen[tipo] = calcular_metricas_embudo(
            df[df["tipo_triada"] == tipo], periodos
        )
    return resumen
