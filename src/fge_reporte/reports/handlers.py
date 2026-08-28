"""Handlers de reportes — reutilizan pipelines existentes."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from config import (
    INPUTS_DIR,
    ORGANIGRAMA_HEADER_ROW,
    PATRONES_TRIADA,
    EXCLUSIONES_PUESTO,
    PERIODOS_ACCESO,
    UMBRAL_APELLIDO,
    UMBRAL_DUDOSO,
    UMBRAL_MATCHING,
)
from src.fge_reporte.common.funnel import analizar_embudo
from src.fge_reporte.common.gw_loader import detectar_user_download
from src.fge_reporte.core.rules.evaluators import get_evaluator
from src.fge_reporte.estructura.analyzer import analizar_cobertura, metricas_resumen, resumen_por_dimension
from src.fge_reporte.estructura.crosswalk_v2 import aplicar_crosswalk
from src.fge_reporte.estructura.duplicados import _guardar_excel
from src.fge_reporte.estructura.excel_reporter import (
    generar_excel_cruce as generar_excel_cruce_estructura,
    generar_excel_pendientes,
)
from src.fge_reporte.estructura.loader import agrupar_por_unidad, filtrar_por_config
from src.fge_reporte.estructura.puesto_config import cargar_config_puestos, df_config_puestos
from src.fge_reporte.organigrama.analyzer import (
    generar_resumen_organigrama,
    metricas_cobertura_area,
    preparar_unidades_para_embudo,
)
from src.fge_reporte.organigrama.consolidado.runner import ejecutar_generacion_consolidado
from src.fge_reporte.organigrama.consolidado_v5.runner import ejecutar_generacion_v5
from src.fge_reporte.organigrama.email_classifier import agregar_por_unidad, clasificar_correos
from src.fge_reporte.organigrama.email_parser import expandir_correos
from src.fge_reporte.organigrama.excel_reporter import (
    generar_excel_analisis as generar_excel_analisis_org,
    generar_excel_brechas,
    generar_excel_clasificados,
    generar_excel_cruce as generar_excel_cruce_org,
)
from src.fge_reporte.organigrama.gw_join import consolidar_unidades, unir_con_gw
from src.fge_reporte.organigrama.hierarchy import filtrar_universo_nivel
from src.fge_reporte.organigrama.loader import cargar_organigrama
from src.fge_reporte.organigrama.pdf_reporter import generar_pdf as generar_pdf_org
from src.fge_reporte.politicas.analyzer import cargar_politicas, evaluar_todas
from src.fge_reporte.politicas.excel_reporter import generar_excel_infractores
from src.fge_reporte.reports import carga_masiva as cm
from src.fge_reporte.reports import correccion_masiva as corr
from src.fge_reporte.reports.run_context import RunContext
from src.fge_reporte.triada.analyzer import generar_resumen_triada
from src.fge_reporte.triada.classifier import clasificar_triada
from src.fge_reporte.triada.excel_reporter import (
    generar_excel_analisis,
    generar_excel_cruce as generar_excel_cruce_triada,
    generar_excel_dudosos,
)
from src.fge_reporte.triada.matcher import realizar_matching
from src.fge_reporte.triada.pdf_reporter import generar_pdf as generar_pdf_triada_fn


def _nivel(ctx: RunContext) -> str:
    return ctx.config.global_settings.get("organigrama_nivel", "UI").upper()


def _asegurar_triada(ctx: RunContext) -> pd.DataFrame:
    cached = ctx.data.artifact("triada_df")
    if cached is not None:
        return cached

    df_rrhh = ctx.data.rrhh_personal()
    df_gw = ctx.data.google_workspace()
    col_puesto = next((c for c in df_rrhh.columns if "puesto" in c.lower() or c == "Puesto"), None)
    if col_puesto is None:
        raise ValueError("No se encontró columna Puesto en personal activo")

    df_rrhh = df_rrhh.copy()
    df_rrhh["tipo_triada"] = df_rrhh[col_puesto].apply(
        lambda p: clasificar_triada(p, PATRONES_TRIADA, EXCLUSIONES_PUESTO)
    )
    df_triada = df_rrhh[df_rrhh["tipo_triada"].notna()].copy()
    df_triada = realizar_matching(df_triada, df_gw, UMBRAL_MATCHING, UMBRAL_DUDOSO, UMBRAL_APELLIDO)
    df_triada = analizar_embudo(df_triada, ctx.fecha_ref, PERIODOS_ACCESO)
    resumen = generar_resumen_triada(df_triada, PERIODOS_ACCESO)
    ctx.data.set_artifact("triada_df", df_triada)
    ctx.data.set_artifact("triada_resumen", resumen)
    return df_triada


def _asegurar_estructura_analisis(ctx: RunContext) -> pd.DataFrame:
    cached = ctx.data.artifact("estructura_analisis")
    if cached is not None:
        return cached

    df_raw = ctx.data.rrhh_estructura()
    config_puestos = cargar_config_puestos()
    df_filtrado = filtrar_por_config(df_raw, config_puestos)
    df_unidades = agrupar_por_unidad(df_filtrado)
    df_cross = aplicar_crosswalk(df_unidades, inputs_dir=INPUTS_DIR)
    df_gw = ctx.data.google_workspace()
    df_analisis = analizar_cobertura(df_cross, df_gw)
    ctx.data.set_artifact("estructura_analisis", df_analisis)
    ctx.data.set_artifact("estructura_resumen", metricas_resumen(df_analisis))
    ctx.data.set_artifact("estructura_config", config_puestos)
    return df_analisis


def _asegurar_organigrama(ctx: RunContext) -> dict:
    cached = ctx.data.artifact("organigrama_state")
    if cached is not None:
        return cached

    nivel = _nivel(ctx)
    df_unidades = cargar_organigrama(INPUTS_DIR, None, ORGANIGRAMA_HEADER_ROW, nivel=nivel)
    df_correos = expandir_correos(df_unidades)
    df_gw = ctx.data.google_workspace()
    df_correos_clas = clasificar_correos(df_correos, df_gw, df_unidades)
    df_por_unidad = agregar_por_unidad(df_correos_clas)
    df_correos_gw = unir_con_gw(df_correos_clas, df_gw, ctx.fecha_ref)
    df_consolidado = consolidar_unidades(df_correos_gw, df_por_unidad)
    df_analisis = preparar_unidades_para_embudo(df_consolidado, ctx.fecha_ref, PERIODOS_ACCESO)
    df_analisis_u = filtrar_universo_nivel(df_analisis, nivel)
    df_por_unidad_u = filtrar_universo_nivel(df_por_unidad, nivel)
    cobertura = metricas_cobertura_area(df_por_unidad_u)
    resumen = generar_resumen_organigrama(df_analisis_u, PERIODOS_ACCESO)

    state = {
        "nivel": nivel,
        "df_unidades": df_unidades,
        "df_correos_clas": df_correos_clas,
        "df_por_unidad": df_por_unidad,
        "df_analisis": df_analisis,
        "df_analisis_u": df_analisis_u,
        "df_gw": df_gw,
        "cobertura": cobertura,
        "resumen": resumen,
    }
    ctx.data.set_artifact("organigrama_state", state)
    return state


def _paths_brechas(ctx: RunContext) -> tuple[Path, Path]:
    cfg = ctx.config
    r_sin = cfg.reporte_por_id("organigrama_sin_correo_area")
    r_acc = cfg.reporte_por_id("organigrama_sin_acceso")
    p_sin = cfg.resolver_ruta_output(r_sin.outputs[0].path, ctx.fecha_ref) if r_sin else ctx.output_path()
    p_acc = cfg.resolver_ruta_output(r_acc.outputs[0].path, ctx.fecha_ref) if r_acc else p_sin
    return p_sin, p_acc


def run_consolidado_organigrama(ctx: RunContext) -> list[Path]:
    stats = ejecutar_generacion_consolidado(verbose=ctx.verbose)
    paths = []
    if stats.get("json"):
        paths.append(ctx.registrar(Path(stats["json"])))
    if stats.get("salida"):
        paths.append(ctx.registrar(Path(stats["salida"])))
    return paths


def run_consolidado_organigrama_v5(ctx: RunContext) -> list[Path]:
    stats = ejecutar_generacion_v5(verbose=ctx.verbose, df_gw=ctx.data.google_workspace())
    ruta = Path(stats["salida"])
    return [ctx.registrar(ruta)]


def run_triada_resumen(ctx: RunContext) -> list[Path]:
    _asegurar_triada(ctx)
    ruta = ctx.registrar(ctx.output_path())
    generar_excel_analisis(ctx.data.artifact("triada_resumen"), PERIODOS_ACCESO, ruta, ctx.fecha_ref)
    return [ruta]


def run_triada_cruce(ctx: RunContext) -> list[Path]:
    df = _asegurar_triada(ctx)
    ruta = ctx.registrar(ctx.output_path())
    generar_excel_cruce_triada(df, ruta)
    return [ruta]


def run_triada_cruce_dudoso(ctx: RunContext) -> list[Path]:
    df = _asegurar_triada(ctx)
    ruta = ctx.registrar(ctx.output_path())
    generar_excel_dudosos(df, ruta)
    return [ruta]


def run_triada_pdf(ctx: RunContext) -> list[Path]:
    df = _asegurar_triada(ctx)
    ruta = ctx.registrar(ctx.output_path())
    generar_pdf_triada_fn(df, ctx.data.artifact("triada_resumen"), PERIODOS_ACCESO, ruta, ctx.fecha_ref)
    return [ruta]


def run_organigrama_clasificados(ctx: RunContext) -> list[Path]:
    st = _asegurar_organigrama(ctx)
    ruta = ctx.registrar(ctx.output_path())
    generar_excel_clasificados(st["df_por_unidad"], st["df_correos_clas"], ruta)
    return [ruta]


def run_organigrama_cruce(ctx: RunContext) -> list[Path]:
    st = _asegurar_organigrama(ctx)
    ruta = ctx.registrar(ctx.output_path())
    generar_excel_cruce_org(st["df_analisis"], ruta)
    return [ruta]


def run_organigrama_resumen(ctx: RunContext) -> list[Path]:
    st = _asegurar_organigrama(ctx)
    ruta = ctx.registrar(ctx.output_path())
    generar_excel_analisis_org(
        st["resumen"], st["cobertura"], PERIODOS_ACCESO, ruta, ctx.fecha_ref, nivel_config=st["nivel"]
    )
    return [ruta]


def run_organigrama_sin_correo_area(ctx: RunContext) -> list[Path]:
    st = _asegurar_organigrama(ctx)
    ruta_area, ruta_acceso = _paths_brechas(ctx)
    generar_excel_brechas(st["df_analisis_u"], ruta_area, ruta_acceso, df_gw=st["df_gw"])
    ctx.registrar(ruta_area)
    ctx.registrar(ruta_acceso)
    return [ruta_area]


def run_organigrama_sin_acceso(ctx: RunContext) -> list[Path]:
    st = _asegurar_organigrama(ctx)
    _, ruta_acceso = _paths_brechas(ctx)
    if not ruta_acceso.exists():
        ruta_area, _ = _paths_brechas(ctx)
        generar_excel_brechas(st["df_analisis_u"], ruta_area, ruta_acceso, df_gw=st["df_gw"])
        ctx.registrar(ruta_area)
    return [ctx.registrar(ruta_acceso)]


def run_organigrama_pdf(ctx: RunContext) -> list[Path]:
    st = _asegurar_organigrama(ctx)
    ruta = ctx.registrar(ctx.output_path())
    generar_pdf_org(st["resumen"], st["cobertura"], PERIODOS_ACCESO, ruta, ctx.fecha_ref, nivel_config=st["nivel"])
    return [ruta]


def run_organigrama_carga_masiva(ctx: RunContext) -> list[Path]:
    ruta = ctx.registrar(ctx.output_path())
    cm.generar_desde_organigrama(ruta, ctx.data.google_workspace())
    return [ruta]


def run_estructura_cruce(ctx: RunContext) -> list[Path]:
    df = _asegurar_estructura_analisis(ctx)
    ruta = ctx.registrar(ctx.output_path())
    generar_excel_cruce_estructura(df, ruta)
    return [ruta]


def run_estructura_pendientes(ctx: RunContext) -> list[Path]:
    df = _asegurar_estructura_analisis(ctx)
    ruta = ctx.registrar(ctx.output_path())
    generar_excel_pendientes(
        df,
        ctx.data.artifact("estructura_resumen"),
        resumen_por_dimension(df, "puesto_canonico"),
        resumen_por_dimension(df, "adscripcion"),
        df_config_puestos(ctx.data.artifact("estructura_config")),
        ruta,
    )
    return [ruta]


def _run_duplicado_excel(ctx: RunContext, evaluator: str, sheet: str, color: str = "C00000") -> list[Path]:
    ev = get_evaluator(evaluator)
    if not ev:
        raise ValueError(f"Evaluador no registrado: {evaluator}")
    df = ev(ctx.data, ctx.report.reglas)
    ruta = ctx.registrar(ctx.output_path())
    _guardar_excel(df, ruta, sheet, color)
    return [ruta]


def run_estructura_duplicados_area(ctx: RunContext) -> list[Path]:
    _asegurar_estructura_analisis(ctx)
    return _run_duplicado_excel(ctx, "duplicados_por_area", "DuplicadosArea")


def run_estructura_duplicados_persona(ctx: RunContext) -> list[Path]:
    _asegurar_estructura_analisis(ctx)
    return _run_duplicado_excel(ctx, "duplicados_por_persona", "DuplicadosPersona")


def run_estructura_area_y_nominal(ctx: RunContext) -> list[Path]:
    _asegurar_estructura_analisis(ctx)
    return _run_duplicado_excel(ctx, "area_y_nominal", "AreaYNominal", "ED7D31")


def run_estructura_carga_masiva(ctx: RunContext) -> list[Path]:
    ruta = ctx.registrar(ctx.output_path())
    cm.generar_desde_estructura(ruta, ctx.data.google_workspace())
    return [ruta]


def run_politicas_infractores(ctx: RunContext) -> list[Path]:
    source = ctx.report.reglas.get("source", "config/politicas_correo.json")
    reglas = cargar_politicas(source)
    df = evaluar_todas(reglas)
    ruta = ctx.registrar(ctx.output_path())
    generar_excel_infractores(df, reglas, ruta)
    return [ruta]


def run_correccion_masiva_organigrama(ctx: RunContext) -> list[Path]:
    ruta = ctx.registrar(ctx.output_path())
    corr.generar_organigrama(ruta, ctx.data.google_workspace())
    return [ruta]


def run_correccion_masiva_generica(ctx: RunContext) -> list[Path]:
    ruta = ctx.registrar(ctx.output_path())
    corr.generar_generico(ruta, ctx.data.google_workspace())
    return [ruta]


def run_errores_estructura(ctx: RunContext) -> list[Path]:
    from src.fge_reporte.organigrama.consolidado.generador import cargar_correos_google
    from src.fge_reporte.organigrama.consolidado.validacion_estructura import auditar_estructura, guardar_reporte

    ruta_est = ctx.data.organigrama_v2_path()
    try:
        ruta_gw = detectar_user_download(INPUTS_DIR, None)
        correos_gw = cargar_correos_google(ruta_gw)
    except FileNotFoundError:
        correos_gw = None
    reporte = auditar_estructura(ruta_est, correos_gw)
    ruta = ctx.registrar(ctx.output_path())
    guardar_reporte(reporte, ruta)
    return [ruta]


def run_unidades_efectivas_debug(ctx: RunContext) -> list[Path]:
    nivel = _nivel(ctx)
    df = cargar_organigrama(INPUTS_DIR, None, ORGANIGRAMA_HEADER_ROW, nivel=nivel)
    ruta = ctx.registrar(ctx.output_path())
    df.to_csv(ruta, index=False, encoding="utf-8-sig")
    return [ruta]


HANDLERS = {
    "consolidado_organigrama": run_consolidado_organigrama,
    "consolidado_organigrama_v5": run_consolidado_organigrama_v5,
    "triada_resumen": run_triada_resumen,
    "triada_cruce": run_triada_cruce,
    "triada_cruce_dudoso": run_triada_cruce_dudoso,
    "triada_pdf": run_triada_pdf,
    "organigrama_clasificados": run_organigrama_clasificados,
    "organigrama_cruce": run_organigrama_cruce,
    "organigrama_resumen": run_organigrama_resumen,
    "organigrama_sin_correo_area": run_organigrama_sin_correo_area,
    "organigrama_sin_acceso": run_organigrama_sin_acceso,
    "organigrama_pdf": run_organigrama_pdf,
    "organigrama_carga_masiva": run_organigrama_carga_masiva,
    "estructura_cruce": run_estructura_cruce,
    "estructura_pendientes": run_estructura_pendientes,
    "estructura_duplicados_area": run_estructura_duplicados_area,
    "estructura_duplicados_persona": run_estructura_duplicados_persona,
    "estructura_area_y_nominal": run_estructura_area_y_nominal,
    "estructura_carga_masiva": run_estructura_carga_masiva,
    "politicas_infractores": run_politicas_infractores,
    "correccion_masiva_organigrama": run_correccion_masiva_organigrama,
    "correccion_masiva_generica": run_correccion_masiva_generica,
    "errores_estructura": run_errores_estructura,
    "unidades_efectivas_debug": run_unidades_efectivas_debug,
}
