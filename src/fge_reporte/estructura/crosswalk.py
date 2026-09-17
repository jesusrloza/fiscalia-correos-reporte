"""Crosswalk ESTRUCTURA RRHH ↔ catálogo de organigrama v5."""
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

from config import INPUTS_DIR, UMBRAL_CROSSWALK_UNIDAD
from src.fge_reporte.common.text import normalizar_nombre, normalizar_token
from src.fge_reporte.organigrama.email_parser import extraer_correos, normalizar_email_institucional
from src.fge_reporte.organigrama.loader import cargar_organigrama


def _nombre_registro(registro: dict) -> str:
    partes = [
        registro.get("apellido_paterno") or "",
        registro.get("apellido_materno") or "",
        registro.get("nombre") or "",
    ]
    return normalizar_nombre(" ".join(p for p in partes if p))


def _cadena_unidad(registro: dict) -> str:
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


def _similitud_unidad(centro: str, adscripcion: str, registro: dict) -> float:
    texto_rrhh = f"{centro} {adscripcion}"
    texto_org = _cadena_unidad(registro)
    if not texto_rrhh.strip() or not texto_org.strip():
        return 0.0
    score_fuzzy = fuzz.token_set_ratio(texto_rrhh, texto_org)
    tok_rrhh = _tokens_unidad(texto_rrhh)
    tok_org = _tokens_unidad(texto_org)
    if tok_rrhh and tok_org:
        overlap = len(tok_rrhh & tok_org) / max(len(tok_rrhh), 1)
        return max(score_fuzzy, overlap * 100)
    return float(score_fuzzy)


def _correos_propuestos(registro: dict) -> list[str]:
    crudos = extraer_correos(registro.get("propuestas") or "")
    if not crudos:
        crudos = extraer_correos(registro.get("correos_raw") or "")
    vistos, unicos = set(), []
    for c in crudos:
        norm = normalizar_email_institucional(c)
        if norm and norm not in vistos:
            vistos.add(norm)
            unicos.append(norm)
    return unicos


def _vacio_match() -> dict:
    return {
        "correo_propuesto": None,
        "correos_organigrama": "",
        "crosswalk_estado": "sin_match",
        "crosswalk_score": 0,
        "unidad_organigrama": None,
        "fila_excel": None,
    }


def df_a_registros(df: pd.DataFrame) -> list[dict]:
    return df.to_dict(orient="records")


def cargar_registros_organigrama(
    inputs_dir: Path | None = None,
    archivo: str | None = None,
) -> list[dict]:
    inputs_dir = inputs_dir or INPUTS_DIR
    df = cargar_organigrama(inputs_dir, archivo)
    print(f"  -> Organigrama (crosswalk): {len(df)} renglones")
    return df_a_registros(df)


def _indice_nombres(registros: list[dict]) -> dict[str, list[dict]]:
    indice: dict[str, list[dict]] = {}
    for reg in registros:
        nombre = _nombre_registro(reg)
        if nombre:
            indice.setdefault(nombre, []).append(reg)
    return indice


def crosswalk_fila(
    row: pd.Series,
    indice: dict[str, list[dict]],
    umbral_unidad: int = UMBRAL_CROSSWALK_UNIDAD,
) -> dict:
    nombre = row.get("nombre_norm", "")
    centro = str(row.get("centro", "") or "")
    adscripcion = str(row.get("adscripcion", "") or "")

    candidatos = indice.get(nombre, [])
    if not candidatos:
        return _vacio_match()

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
            "correos_organigrama": "",
            "crosswalk_estado": "sin_match",
            "crosswalk_score": round(score, 1) if score >= 0 else 0,
            "unidad_organigrama": _cadena_unidad(candidatos[0]) if candidatos else None,
            "fila_excel": candidatos[0].get("fila_excel") if candidatos else None,
        }

    correos = _correos_propuestos(mejor)
    return {
        "correo_propuesto": correos[0] if correos else None,
        "correos_organigrama": "; ".join(correos),
        "crosswalk_estado": estado,
        "crosswalk_score": round(score, 1),
        "unidad_organigrama": _cadena_unidad(mejor),
        "fila_excel": mejor.get("fila_excel"),
    }


def aplicar_crosswalk(
    df: pd.DataFrame,
    registros: list[dict] | None = None,
    registros_v2: list[dict] | None = None,
    inputs_dir: Path | None = None,
    umbral_unidad: int = UMBRAL_CROSSWALK_UNIDAD,
) -> pd.DataFrame:
    if registros is None:
        registros = registros_v2
    if registros is None:
        registros = cargar_registros_organigrama(inputs_dir)
    indice = _indice_nombres(registros)

    resultados = [crosswalk_fila(row, indice, umbral_unidad) for _, row in df.iterrows()]
    extra = pd.DataFrame(resultados, index=df.index)
    return pd.concat([df.reset_index(drop=True), extra.reset_index(drop=True)], axis=1)
