"""Parseo de celdas con uno o más correos."""
import re

import pandas as pd

from config import DOMINIOS_INSTITUCIONALES

_SEPARADORES = re.compile(r"[,;]\s*|\s+y\s+", re.IGNORECASE)
_EMAIL_RE = re.compile(
    r"^[\w.\-]+@(" + "|".join(re.escape(d) for d in DOMINIOS_INSTITUCIONALES) + r")$"
)
RE_CORREO = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")

_DOMAIN_TYPOS = {
    "@fiscaliamichoacan.go.mx": "@fiscaliamichoacan.gob.mx",
    "@comsoc.fiscaliamichoacan.go.mx": "@comsoc.fiscaliamichoacan.gob.mx",
}


def normalizar_email_institucional(email: str) -> str:
    """Normaliza un correo institucional: minúsculas y corrección de typos de dominio."""
    if not email or "@" not in str(email):
        return ""
    texto = str(email).strip().lower()
    for typo, canonico in _DOMAIN_TYPOS.items():
        if texto.endswith(typo):
            return texto[: -len(typo)] + canonico
    return texto


def extraer_correos(texto) -> list[str]:
    if texto is None or (isinstance(texto, float) and pd.isna(texto)):
        return []
    encontrados = [normalizar_email_institucional(c) for c in RE_CORREO.findall(str(texto))]
    vistos, unicos = set(), []
    for c in encontrados:
        if c and c not in vistos:
            vistos.add(c)
            unicos.append(c)
    return unicos


def parsear_correos_celda(valor) -> list[str]:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return []
    texto = str(valor).strip()
    if not texto or texto.lower() == "nan":
        return []
    partes = _SEPARADORES.split(texto)
    correos = []
    for p in partes:
        email = p.strip().lower()
        if "@" not in email:
            continue
        if _EMAIL_RE.match(email):
            correos.append(email)
    return correos


def expandir_correos(df_unidades: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for _, row in df_unidades.iterrows():
        correos = parsear_correos_celda(row["correos_raw"])
        if not correos:
            filas.append({
                "id_renglon": row["id_renglon"],
                "unidad_responsable": row["unidad_responsable"],
                "unidad_ejecutora": row.get("unidad_ejecutora"),
                "unidad_informante": row.get("unidad_informante"),
                "unidad_efectiva": row["unidad_efectiva"],
                "nivel": row["nivel"],
                "nivel_renglon": row.get("nivel_renglon"),
                "correos_raw": row["correos_raw"],
                "email": None,
                "local_part": None,
            })
            continue
        for email in correos:
            filas.append({
                "id_renglon": row["id_renglon"],
                "unidad_responsable": row["unidad_responsable"],
                "unidad_ejecutora": row.get("unidad_ejecutora"),
                "unidad_informante": row.get("unidad_informante"),
                "unidad_efectiva": row["unidad_efectiva"],
                "nivel": row["nivel"],
                "nivel_renglon": row.get("nivel_renglon"),
                "correos_raw": row["correos_raw"],
                "email": email,
                "local_part": email.split("@")[0],
            })
    return pd.DataFrame(filas)
