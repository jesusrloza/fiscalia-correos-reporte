"""Resuelve adscripciones cortas a notación breadcrumb larga."""
from __future__ import annotations

from src.fge_reporte.common.text import normalizar_nombre
from src.fge_reporte.core.dominio import cargar_adscripciones_map


class AdscripcionResolver:
    def __init__(self, mapeos: dict[str, str] | None = None):
        self._mapeos = mapeos if mapeos is not None else cargar_adscripciones_map()
        self._norm_index = {
            normalizar_nombre(k): v for k, v in self._mapeos.items()
        }
        self.sin_mapear: set[str] = set()

    def resolver(self, adscripcion: str | None) -> str:
        if not adscripcion or not str(adscripcion).strip():
            return ""
        texto = str(adscripcion).strip()
        if " -> " in texto:
            return texto
        if texto in self._mapeos:
            return self._mapeos[texto]
        norm = normalizar_nombre(texto)
        if norm in self._norm_index:
            return self._norm_index[norm]
        self.sin_mapear.add(texto)
        return texto

    def aplicar_columna(self, df, col_origen: str = "adscripcion", col_destino: str = "adscripcion_larga"):
        if col_origen not in df.columns:
            return df
        out = df.copy()
        out[col_destino] = out[col_origen].astype(str).map(self.resolver)
        return out
