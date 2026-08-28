"""Evaluadores nombrados para reglas complejas."""
from __future__ import annotations

from typing import Callable

import pandas as pd

from src.fge_reporte.core.data_context import DataContext
from src.fge_reporte.estructura.duplicados import (
    duplicados_por_area,
    duplicados_por_persona,
    estructura_area_y_nominal,
)

EvaluatorFn = Callable[[DataContext, dict], pd.DataFrame]

_REGISTRY: dict[str, EvaluatorFn] = {}


def register(name: str):
    def decorator(fn: EvaluatorFn):
        _REGISTRY[name] = fn
        return fn
    return decorator


def get_evaluator(name: str) -> EvaluatorFn | None:
    return _REGISTRY.get(name)


@register("duplicados_por_area")
def eval_duplicados_area(ctx: DataContext, reglas: dict) -> pd.DataFrame:
    df_analisis = ctx.artifact("estructura_analisis")
    df_gw = ctx.google_workspace()
    if df_analisis is None:
        return pd.DataFrame()
    from src.fge_reporte.estructura.loader import agrupar_por_unidad, filtrar_por_config
    from src.fge_reporte.estructura.puesto_config import cargar_config_puestos
    df_est = ctx.rrhh_estructura()
    config = cargar_config_puestos()
    df_unidades = agrupar_por_unidad(filtrar_por_config(df_est, config))
    return duplicados_por_area(df_gw, df_unidades)


@register("duplicados_por_persona")
def eval_duplicados_persona(ctx: DataContext, reglas: dict) -> pd.DataFrame:
    excluir_triada = any(
        isinstance(e, dict) and e.get("ref") == "excluir_triada"
        for e in reglas.get("exclude", [])
    )
    df_est = ctx.rrhh_estructura()
    df_gw = ctx.google_workspace()
    dup = duplicados_por_persona(df_est, df_gw)
    if excluir_triada and not dup.empty:
        from config import PATRONES_TRIADA, EXCLUSIONES_PUESTO
        from src.fge_reporte.triada.classifier import clasificar_triada
        if "puesto" in dup.columns:
            dup = dup[
                ~dup["puesto"].apply(
                    lambda p: clasificar_triada(p, PATRONES_TRIADA, EXCLUSIONES_PUESTO) is not None
                )
            ]
    return dup


@register("area_y_nominal")
def eval_area_y_nominal(ctx: DataContext, reglas: dict) -> pd.DataFrame:
    df_est = ctx.rrhh_estructura()
    df_gw = ctx.google_workspace()
    from src.fge_reporte.estructura.loader import agrupar_por_unidad, filtrar_por_config
    from src.fge_reporte.estructura.puesto_config import cargar_config_puestos
    config = cargar_config_puestos()
    df_unidades = agrupar_por_unidad(filtrar_por_config(df_est, config))
    return estructura_area_y_nominal(df_est, df_gw, df_unidades)
