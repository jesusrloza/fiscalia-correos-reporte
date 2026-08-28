"""Orquestador principal de reportes."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from src.fge_reporte.core.config_loader import AppConfig, cargar_config, validar_schema
from src.fge_reporte.core.data_context import DataContext
from src.fge_reporte.core.dependency_graph import insumos_requeridos, resolver_orden
from src.fge_reporte.reports.registry import obtener_handler
from src.fge_reporte.reports.run_context import RunContext


def validar(config_path: Path | None = None) -> tuple[AppConfig, list[str]]:
    config = cargar_config(config_path)
    errores = validar_schema(config)
    data = DataContext(config=config, fecha_ref=config.fecha_referencia or datetime.now())
    habilitados = {r.id for r in config.reportes_habilitados()}
    if config.debug:
        debug_r = config.reporte_por_id("unidades_efectivas_debug")
        if debug_r:
            habilitados.add("unidades_efectivas_debug")
    reqs = insumos_requeridos(config, habilitados)
    errores.extend(data.validar_insumos(reqs))
    try:
        resolver_orden(config)
    except ValueError as e:
        errores.append(str(e))
    return config, errores


def ejecutar(
    config_path: Path | None = None,
    solo_ids: list[str] | None = None,
    verbose: bool = True,
) -> list[Path]:
    config, errores = validar(config_path)
    if errores:
        raise RuntimeError("Validación fallida:\n  - " + "\n  - ".join(errores))

    fecha_ref = config.fecha_referencia or datetime.now()
    data = DataContext(config=config, fecha_ref=fecha_ref)
    orden = resolver_orden(config, solo_ids)

    if verbose:
        print("=" * 60)
        print("  FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN")
        print("  Reportes de correos institucionales")
        print(f"  Fecha de referencia: {fecha_ref.strftime('%d/%m/%Y %H:%M')}")
        print(f"  Reportes a generar: {len(orden)}")
        print("=" * 60)

    todos_archivos: list[Path] = []
    por_id = {r.id: r for r in config.reportes}

    for rid in orden:
        report = por_id[rid]
        if solo_ids and rid not in solo_ids:
            # resolver_orden already filtered transitive deps; solo_ids filters roots
            pass
        if not report.enabled and rid != "unidades_efectivas_debug":
            continue
        if rid == "unidades_efectivas_debug" and not config.debug:
            continue

        if verbose:
            print(f"\n[{report.titulo or rid}]")
            if report.descripcion:
                print(f"  {report.descripcion.strip()[:120]}")

        handler = obtener_handler(rid)
        ctx = RunContext(config=config, data=data, report=report, fecha_ref=fecha_ref, verbose=verbose)
        paths = handler(ctx)
        todos_archivos.extend(paths)
        if verbose:
            for p in paths:
                print(f"  -> {p}")

    if verbose:
        print("\n" + "=" * 60)
        print(f"  [OK] Completado — {len(todos_archivos)} archivo(s) generado(s)")
        print("=" * 60)

    return todos_archivos


def listar(config_path: Path | None = None) -> None:
    config = cargar_config(config_path)
    print(f"Configuración: {config.config_path}\n")
    print(f"{'ID':<35} {'Estado':<8} Título")
    print("-" * 70)
    for r in config.reportes:
        estado = "ON" if r.enabled else "off"
        print(f"{r.id:<35} {estado:<8} {r.titulo}")
