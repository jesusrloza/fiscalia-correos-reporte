"""Cadena de identidad RRHH ↔ Google Workspace."""
from __future__ import annotations

import pandas as pd
from rapidfuzz import fuzz

from src.fge_reporte.common.text import normalizar_nombre


def _curp_valido(valor) -> bool:
    if pd.isna(valor):
        return False
    s = str(valor).strip().upper()
    return len(s) == 18 and s.isalnum()


class IdentityResolver:
    """CURP exacto → nombre normalizado → fuzzy → contexto org."""

    def __init__(
        self,
        umbral_fuzzy: int = 85,
        umbral_dudoso: int = 70,
    ):
        self.umbral_fuzzy = umbral_fuzzy
        self.umbral_dudoso = umbral_dudoso

    def indice_gw_por_curp(self, df_gw: pd.DataFrame) -> dict[str, pd.Series]:
        col = next((c for c in df_gw.columns if c.lower() == "curp"), None)
        if not col:
            return {}
        idx = {}
        for _, row in df_gw.iterrows():
            curp = str(row.get(col, "")).strip().upper()
            if _curp_valido(curp):
                idx[curp] = row
        return idx

    def indice_gw_por_nombre(self, df_gw: pd.DataFrame) -> dict[str, pd.Series]:
        if "nombre_norm_gw" not in df_gw.columns:
            return {}
        idx = {}
        for _, row in df_gw.iterrows():
            n = row.get("nombre_norm_gw")
            if n and n not in idx:
                idx[n] = row
        return idx

    def cruzar_fila(
        self,
        fila_rrhh: pd.Series,
        df_gw: pd.DataFrame,
        idx_curp: dict | None = None,
        idx_nombre: dict | None = None,
    ) -> tuple[pd.Series | None, str, float]:
        idx_curp = idx_curp if idx_curp is not None else self.indice_gw_por_curp(df_gw)
        idx_nombre = idx_nombre if idx_nombre is not None else self.indice_gw_por_nombre(df_gw)

        curp_rrhh = fila_rrhh.get("CURP") or fila_rrhh.get("curp")
        if _curp_valido(curp_rrhh):
            hit = idx_curp.get(str(curp_rrhh).strip().upper())
            if hit is not None:
                return hit, "curp_exacto", 100.0

        nombre_rrhh = fila_rrhh.get("Nombre") or fila_rrhh.get("nombre_completo") or ""
        if not nombre_rrhh:
            parts = [
                fila_rrhh.get("nombre", fila_rrhh.get("Nombres", "")),
                fila_rrhh.get("paterno", fila_rrhh.get("Paterno", "")),
                fila_rrhh.get("materno", fila_rrhh.get("Materno", "")),
            ]
            nombre_rrhh = " ".join(str(p) for p in parts if p and str(p) != "nan")
        norm = normalizar_nombre(str(nombre_rrhh))
        if norm and norm in idx_nombre:
            return idx_nombre[norm], "nombre_exacto", 100.0

        if norm and "nombre_norm_gw" in df_gw.columns:
            mejor_score = 0.0
            mejor_row = None
            for _, gw_row in df_gw.iterrows():
                score = fuzz.token_sort_ratio(norm, gw_row.get("nombre_norm_gw", ""))
                if score > mejor_score:
                    mejor_score = score
                    mejor_row = gw_row
            if mejor_row is not None and mejor_score >= self.umbral_dudoso:
                metodo = "fuzzy" if mejor_score >= self.umbral_fuzzy else "fuzzy"
                return mejor_row, metodo, float(mejor_score)

        adscripcion = str(
            fila_rrhh.get("Área")
            or fila_rrhh.get("area")
            or fila_rrhh.get("adscripcion", "")
        ).lower()
        if adscripcion and "department" in df_gw.columns:
            subset = df_gw[df_gw["department"].astype(str).str.lower().str.contains(
                normalizar_nombre(adscripcion)[:20], na=False
            )]
            if len(subset) == 1:
                return subset.iloc[0], "org", 50.0

        return None, "sin_cruce", 0.0

    def cruzar_dataframe(
        self,
        df_rrhh: pd.DataFrame,
        df_gw: pd.DataFrame,
    ) -> pd.DataFrame:
        idx_curp = self.indice_gw_por_curp(df_gw)
        idx_nombre = self.indice_gw_por_nombre(df_gw)
        metodos = []
        similitudes = []
        emails = []
        for _, row in df_rrhh.iterrows():
            gw_row, metodo, sim = self.cruzar_fila(row, df_gw, idx_curp, idx_nombre)
            metodos.append(metodo)
            similitudes.append(sim)
            emails.append(gw_row.get("email") if gw_row is not None else None)
        out = df_rrhh.copy()
        out["metodo_cruce"] = metodos
        out["similitud_cruce"] = similitudes
        out["email_gw"] = emails
        return out
