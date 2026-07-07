"""Crosswalk ESTRUCTURA RRHH ↔ Excel de estructura V2 (propuesta de correos)."""
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

from config import ESTRUCTURA_V2_FILE, INPUTS_DIR, UMBRAL_CROSSWALK_UNIDAD
from src.fge_reporte.common.text import normalizar_nombre, normalizar_token
from src.fge_reporte.organigrama.consolidado.estructura import (
    extraer_correos,
    leer_filas,
    normalizar_email_institucional,
)
from src.fge_reporte.common.gw_loader import detectar_archivo_estructura


def _nombre_v2(registro: dict) -> str:
    partes = [
        registro.get("apellido_paterno") or "",
        registro.get("apellido_materno") or "",
        registro.get("nombre") or "",
    ]
    return normalizar_nombre(" ".join(p for p in partes if p))


def _cadena_unidad_v2(registro: dict) -> str:
    partes = [
        registro.get("unidad_responsable"),
        registro.get("unidad_ejecutora"),
        registro.get("unidad_informante"),
        registro.get("unidad_final"),
    ]
    return " ".join(str(p) for p in partes if p and str(p).strip())


def _tokens_unidad(texto: str) -> set[str]:
    if not texto:
        return set()
    norm = normalizar_token(texto)
    tokens = set()
    if len(norm) >= 4:
        tokens.add(norm)
    for parte in texto.lower().replace(".", " ").split():
        t = normalizar_token(parte)
        if len(t) >= 4:
            tokens.add(t)
    return tokens


def _similitud_unidad(centro: str, adscripcion: str, registro_v2: dict) -> float:
    texto_rrhh = f"{centro} {adscripcion}"
    texto_v2 = _cadena_unidad_v2(registro_v2)
    if not texto_rrhh.strip() or not texto_v2.strip():
        return 0.0
    score_fuzzy = fuzz.token_set_ratio(texto_rrhh, texto_v2)
    tok_rrhh = _tokens_unidad(texto_rrhh)
    tok_v2 = _tokens_unidad(texto_v2)
    if tok_rrhh and tok_v2:
        overlap = len(tok_rrhh & tok_v2) / max(len(tok_rrhh), 1)
        return max(score_fuzzy, overlap * 100)
    return float(score_fuzzy)


def _correos_v2(registro: dict) -> list[str]:
    crudos = extraer_correos(" ".join(filter(None, [registro.get("correo"), registro.get("alias")])))
    vistos, unicos = set(), []
    for c in crudos:
        norm = normalizar_email_institucional(c)
        if norm and norm not in vistos:
            vistos.add(norm)
            unicos.append(norm)
    return unicos


def cargar_registros_v2(inputs_dir: Path | None = None, archivo: str | None = None) -> list[dict]:
    inputs_dir = inputs_dir or INPUTS_DIR
    ruta = detectar_archivo_estructura(inputs_dir, archivo or ESTRUCTURA_V2_FILE)
    print(f"  -> Estructura V2 (crosswalk): {ruta.name}")
    return leer_filas(ruta)


def _indice_nombres_v2(registros: list[dict]) -> dict[str, list[dict]]:
    indice: dict[str, list[dict]] = {}
    for reg in registros:
        nombre = _nombre_v2(reg)
        if nombre:
            indice.setdefault(nombre, []).append(reg)
    return indice


def crosswalk_fila(
    row: pd.Series,
    indice_v2: dict[str, list[dict]],
    umbral_unidad: int = UMBRAL_CROSSWALK_UNIDAD,
) -> dict:
    nombre = row.get("nombre_norm", "")
    centro = str(row.get("centro", "") or "")
    adscripcion = str(row.get("adscripcion", "") or "")

    candidatos = indice_v2.get(nombre, [])
    if not candidatos:
        return {
            "correo_propuesto": None,
            "alias_propuesto": None,
            "correos_v2": "",
            "crosswalk_estado": "sin_match",
            "crosswalk_score": 0,
            "v2_unidad": None,
            "v2_fila_excel": None,
        }

    if len(candidatos) == 1:
        mejor = candidatos[0]
        score = _similitud_unidad(centro, adscripcion, mejor)
        estado = "exacto" if score >= umbral_unidad else "fuzzy"
    else:
        mejor, score = None, -1.0
        for cand in candidatos:
            s = _similitud_unidad(centro, adscripcion, cand)
            if s > score:
                score = s
                mejor = cand
        estado = "exacto" if score >= 90 else "fuzzy" if score >= umbral_unidad else "sin_match"

    if mejor is None or score < umbral_unidad:
        return {
            "correo_propuesto": None,
            "alias_propuesto": None,
            "correos_v2": "",
            "crosswalk_estado": "sin_match",
            "crosswalk_score": round(score, 1) if score >= 0 else 0,
            "v2_unidad": _cadena_unidad_v2(candidatos[0]) if candidatos else None,
            "v2_fila_excel": candidatos[0].get("fila_excel") if candidatos else None,
        }

    correos = _correos_v2(mejor)
    correo_principal = correos[0] if correos else None
    alias = correos[1] if len(correos) > 1 else None

    return {
        "correo_propuesto": correo_principal,
        "alias_propuesto": alias,
        "correos_v2": "; ".join(correos),
        "crosswalk_estado": estado,
        "crosswalk_score": round(score, 1),
        "v2_unidad": _cadena_unidad_v2(mejor),
        "v2_fila_excel": mejor.get("fila_excel"),
    }


def aplicar_crosswalk(
    df: pd.DataFrame,
    registros_v2: list[dict] | None = None,
    inputs_dir: Path | None = None,
    umbral_unidad: int = UMBRAL_CROSSWALK_UNIDAD,
) -> pd.DataFrame:
    registros_v2 = registros_v2 if registros_v2 is not None else cargar_registros_v2(inputs_dir)
    indice = _indice_nombres_v2(registros_v2)

    resultados = [crosswalk_fila(row, indice, umbral_unidad) for _, row in df.iterrows()]
    extra = pd.DataFrame(resultados, index=df.index)
    return pd.concat([df.reset_index(drop=True), extra.reset_index(drop=True)], axis=1)
