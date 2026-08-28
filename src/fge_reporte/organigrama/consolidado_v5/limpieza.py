"""Limpieza de nombres de unidad y conteos residuales en UE."""
from __future__ import annotations

import re

_RE_ASTERISCOS = re.compile(r"\*{2,}")
_RE_NOTA_NUMERICA = re.compile(r"\(\s*\d+\s*\)")
_RE_CONTEO = re.compile(r"^\d+(\.0+)?$")
_RE_ESPACIOS = re.compile(r"\s+")


def es_conteo_unidades(valor) -> bool:
    """True si la celda es un entero (p. ej. 4 o 5.0) usado como conteo de hijas."""
    if valor is None:
        return False
    return bool(_RE_CONTEO.fullmatch(str(valor).strip()))


def vaciar_si_conteo(valor) -> str | None:
    if valor is None or es_conteo_unidades(valor):
        return None
    texto = str(valor).strip()
    return texto or None


def limpiar_nombre_unidad(texto) -> str | None:
    """Quita *** y notas '(3)'; conserva acrónimos con letras, p. ej. (CJIM)."""
    if texto is None:
        return None
    s = str(texto).strip()
    if not s or s.lower() in ("nan", "none"):
        return None
    if es_conteo_unidades(s):
        return None
    s = _RE_ASTERISCOS.sub("", s)
    s = _RE_NOTA_NUMERICA.sub("", s)
    s = _RE_ESPACIOS.sub(" ", s).strip(" -/,")
    return s or None
