"""Carga configuración de dominio FGE desde JSON."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from config import BASE_DIR

DOMINIO_DIR = BASE_DIR / "config" / "dominio"


@lru_cache(maxsize=1)
def cargar_clasificacion_correos() -> dict:
    with open(DOMINIO_DIR / "clasificacion_correos.json", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def cargar_triada_config() -> dict:
    with open(DOMINIO_DIR / "triada.json", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def cargar_umbrales() -> dict:
    with open(DOMINIO_DIR / "umbrales.json", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def cargar_adscripciones_map() -> dict[str, str]:
    path = BASE_DIR / "config" / "adscripciones_map.json"
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return dict(data.get("mapeos", {}))
