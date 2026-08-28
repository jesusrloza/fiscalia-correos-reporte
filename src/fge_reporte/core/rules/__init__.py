"""Motor de reglas declarativas."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

from config import BASE_DIR


def _resolve_ref(value: str, reglas_compartidas: dict) -> dict:
    if isinstance(value, dict) and "ref" in value:
        ref = value["ref"]
        if ref not in reglas_compartidas:
            raise KeyError(f"Regla compartida no encontrada: {ref}")
        shared = reglas_compartidas[ref]
        return shared.get("filter", shared)
    return value


def _resolve_in_ref(value: Any) -> Any:
    if isinstance(value, str) and value.startswith("config/") and "#" in value:
        path, key = value.split("#", 1)
        full = BASE_DIR / path
        with open(full, encoding="utf-8") as f:
            data = json.load(f)
        if key == "incluidos":
            return [p["puesto"] for p in data.get("puestos", []) if p.get("incluir")]
        return data.get(key, [])
    return value


def _eval_leaf(row: pd.Series, cond: dict) -> bool:
    field = cond.get("field")
    op = cond.get("op", "eq")
    value = _resolve_in_ref(cond.get("value"))

    if field not in row.index:
        return False
    actual = row[field]

    if op == "eq":
        return actual == value
    if op == "ne":
        return actual != value
    if op == "gt":
        return pd.notna(actual) and actual > value
    if op == "gte":
        return pd.notna(actual) and actual >= value
    if op == "lt":
        return pd.notna(actual) and actual < value
    if op == "in":
        return actual in value
    if op == "not_in":
        return actual not in value
    if op == "contains":
        return value in str(actual)
    if op == "matches":
        return bool(re.search(str(value), str(actual), re.I))
    if op == "is_null":
        return pd.isna(actual) or actual == "" or actual is None
    if op == "not_null":
        return pd.notna(actual) and actual != "" and actual is not None
    raise ValueError(f"Operador desconocido: {op}")


def evaluar_condicion(row: pd.Series, node: dict, reglas_compartidas: dict | None = None) -> bool:
    reglas_compartidas = reglas_compartidas or {}
    if "all" in node:
        return all(evaluar_condicion(row, c, reglas_compartidas) for c in node["all"])
    if "any" in node:
        return any(evaluar_condicion(row, c, reglas_compartidas) for c in node["any"])
    if "ref" in node:
        resolved = _resolve_ref(node, reglas_compartidas)
        if isinstance(resolved, dict):
            return evaluar_condicion(row, resolved, reglas_compartidas)
        return bool(resolved)
    return _eval_leaf(row, node)


def filtrar_dataframe(
    df: pd.DataFrame,
    reglas: dict,
    reglas_compartidas: dict | None = None,
) -> pd.DataFrame:
    if not reglas or "filter" not in reglas:
        return df
    reglas_compartidas = reglas_compartidas or {}
    filtro = reglas["filter"]
    mask = df.apply(lambda row: evaluar_condicion(row, filtro, reglas_compartidas), axis=1)
    out = df[mask].copy()
    for excl in reglas.get("exclude", []):
        resolved = _resolve_ref(excl, reglas_compartidas) if isinstance(excl, dict) else excl
        if isinstance(resolved, dict):
            excl_mask = df.apply(lambda row: evaluar_condicion(row, resolved, reglas_compartidas), axis=1)
            out = out[~out.index.isin(df[excl_mask].index)]
    return out
