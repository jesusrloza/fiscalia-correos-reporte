"""Configuración de puestos incluidos en el reporte de estructura."""
import json
import re
from pathlib import Path

import pandas as pd

from config import BASE_DIR, PUESTOS_ESTRUCTURA_CONFIG

# Variantes de PUESTO en ESTRUCTURA → forma canónica
VARIANTES_PUESTO: dict[str, str] = {
    "DIRECTOR ÁREA A": "DIRECTOR DE ÁREA A",
    'DIRECTOR ÁREA "A"': "DIRECTOR DE ÁREA A",
    "DIRECTOR DE ÁREA A": "DIRECTOR DE ÁREA A",
    "DIRECTOR ÁREA B": "DIRECTOR DE ÁREA B",
    "DIRECTOR DE ÁREA B": "DIRECTOR DE ÁREA B",
}

_RE_SUFIJO_ABC = re.compile(r" [ABC]$")


def normalizar_puesto(puesto: str) -> str:
    if not isinstance(puesto, str):
        return ""
    texto = puesto.strip().upper()
    texto = re.sub(r"\s+", " ", texto)
    return VARIANTES_PUESTO.get(texto, texto)


def familia_puesto(puesto_canonico: str) -> str:
    """Quita sufijo ' A', ' B' o ' C' al final del puesto canónico."""
    canon = normalizar_puesto(puesto_canonico)
    if _RE_SUFIJO_ABC.search(canon):
        return canon[:-2].strip()
    return canon


def ruta_config_puestos(ruta: str | Path | None = None) -> Path:
    return Path(ruta) if ruta else BASE_DIR / PUESTOS_ESTRUCTURA_CONFIG


def _entradas_ordenadas(config: dict) -> list[dict]:
    """Entradas del config ordenadas por longitud de puesto (más específico primero)."""
    entradas = list(config.get("puestos", []))
    return sorted(
        entradas,
        key=lambda x: len(normalizar_puesto(str(x.get("puesto", "")))),
        reverse=True,
    )


def resolver_inclusion(puesto_canonico: str, config: dict) -> bool:
    """Determina si un puesto canónico del Excel está incluido según el config."""
    canon = normalizar_puesto(puesto_canonico)
    if not canon:
        return False
    familia = familia_puesto(canon)
    for item in _entradas_ordenadas(config):
        clave = normalizar_puesto(str(item.get("puesto", "")))
        if not clave:
            continue
        if canon == clave or familia == clave:
            return bool(item.get("incluir", True))
    return False


def generar_config_desde_df(df: pd.DataFrame) -> dict:
    """Genera semilla de config agrupada por familia de puesto."""
    familias: set[str] = set()
    for _, row in df.iterrows():
        canon = normalizar_puesto(str(row.get("puesto", "")))
        if canon:
            familias.add(familia_puesto(canon))
    puestos = [{"puesto": f, "incluir": True} for f in sorted(familias)]
    return {"puestos": puestos}


def cargar_config_puestos(ruta: str | Path | None = None) -> dict:
    path = ruta_config_puestos(ruta)
    if not path.exists():
        raise FileNotFoundError(f"No se encontró config de puestos: {path}")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def guardar_config_puestos(config: dict, ruta: str | Path | None = None) -> Path:
    path = ruta_config_puestos(ruta)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(config, fh, ensure_ascii=False, indent=2)
    return path


def df_config_puestos(config: dict) -> pd.DataFrame:
    return pd.DataFrame(config.get("puestos", []))
