"""Cruce de correos de área con Google Workspace."""
import pandas as pd

from config import PERIODOS_ACCESO
from src.fge_reporte.common.funnel import analizar_embudo
from src.fge_reporte.common.gw_loader import indice_gw_por_email


def unir_con_gw(df_correos_clas: pd.DataFrame, df_gw: pd.DataFrame, fecha_ref) -> pd.DataFrame:
    idx = indice_gw_por_email(df_gw)
    df = df_correos_clas.copy()

    def _gw_val(email, field):
        if pd.isna(email) or email not in idx.index:
            return None
        return idx.loc[email, field]

    df["en_gw"] = df["email"].apply(lambda e: e in idx.index if pd.notna(e) else False)
    df["last_sign_in"] = df["email"].apply(lambda e: _gw_val(e, "last_sign_in"))
    df["gw_status"] = df["email"].apply(lambda e: _gw_val(e, "gw_status"))
    df["first_name_gw"] = df["email"].apply(lambda e: _gw_val(e, "first_name"))
    df["last_name_gw"] = df["email"].apply(lambda e: _gw_val(e, "last_name"))

    mask_area = df["clasificacion"] == "area"
    df_area = df[mask_area].copy()
    if not df_area.empty:
        df_area = analizar_embudo(df_area, fecha_ref, PERIODOS_ACCESO)
        for col in ("fecha_ultimo_acceso", "dias_desde_acceso", "periodo_acceso", "tiene_correo", "ha_accedido"):
            df.loc[mask_area, col] = df_area[col].values
    else:
        for col in ("fecha_ultimo_acceso", "dias_desde_acceso", "periodo_acceso", "tiene_correo", "ha_accedido"):
            df[col] = None if col not in ("tiene_correo", "ha_accedido") else False

    return df


def _nombre_gw(row) -> str | None:
    first = row.get("first_name_gw")
    last = row.get("last_name_gw")
    if pd.isna(first):
        first = ""
    if pd.isna(last):
        last = ""
    nombre = f"{str(first).strip()} {str(last).strip()}".strip()
    return nombre or None


def consolidar_unidades(df_correos_gw: pd.DataFrame, df_por_unidad: pd.DataFrame) -> pd.DataFrame:
    df = df_por_unidad.copy()
    area_rows = df_correos_gw[df_correos_gw["clasificacion"] == "area"]
    nominal_rows_all = df_correos_gw[df_correos_gw["clasificacion"] == "nominal"]

    metricas = []
    for _, row in df.iterrows():
        rid = row["id_renglon"]
        correos_area = area_rows[area_rows["id_renglon"] == rid]
        nominal_rows = nominal_rows_all[nominal_rows_all["id_renglon"] == rid]
        en_gw = bool(correos_area["en_gw"].any()) if not correos_area.empty else False
        ha_accedido = bool(correos_area["ha_accedido"].any()) if not correos_area.empty and "ha_accedido" in correos_area.columns else False

        nombres = []
        for _, nrow in nominal_rows.iterrows():
            nombre = _nombre_gw(nrow)
            if nombre:
                nombres.append(nombre)

        correo_ref = None
        fecha_acceso = None
        periodo = "Sin correo de área"
        if not correos_area.empty:
            if "fecha_ultimo_acceso" in correos_area.columns:
                con_fecha = correos_area[correos_area["fecha_ultimo_acceso"].notna()]
                if not con_fecha.empty:
                    mejor = con_fecha.loc[con_fecha["fecha_ultimo_acceso"].idxmax()]
                    correo_ref = mejor["email"]
                    fecha_acceso = mejor["fecha_ultimo_acceso"]
                    periodo = mejor.get("periodo_acceso", "Sin acceso")
                else:
                    correo_ref = correos_area["email"].dropna().iloc[0] if correos_area["email"].notna().any() else None
                    periodo = "Sin acceso"
            else:
                correo_ref = correos_area["email"].dropna().iloc[0] if correos_area["email"].notna().any() else None

        metricas.append({
            "correo_area_referencia": correo_ref,
            "en_gw": en_gw,
            "ha_accedido": ha_accedido,
            "fecha_ultimo_acceso": fecha_acceso,
            "periodo_acceso": periodo,
            "nombres_nominales": "; ".join(nombres),
        })

    return pd.concat([df.reset_index(drop=True), pd.DataFrame(metricas)], axis=1)
