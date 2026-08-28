"""Resolución de dependencias entre reportes."""
from __future__ import annotations

from collections import deque

from src.fge_reporte.core.config_loader import AppConfig, ReportDef

_INSUMOS = {"google_workspace", "rrhh_personal", "rrhh_estructura", "organigrama_v2"}


def _deps_transitivos(reportes: dict[str, ReportDef], root_id: str, visitados: set[str]) -> set[str]:
    if root_id in visitados or root_id in _INSUMOS:
        return set()
    visitados.add(root_id)
    r = reportes.get(root_id)
    if not r:
        return set()
    deps = {root_id}
    for req in r.requires:
        deps |= _deps_transitivos(reportes, req, visitados)
    return deps


def resolver_orden(config: AppConfig, solo_ids: list[str] | None = None) -> list[str]:
    """Orden topológico de reportes a ejecutar (insumos implícitos vía data layer)."""
    por_id = {r.id: r for r in config.reportes}
    habilitados = {r.id for r in config.reportes if r.enabled}

    if solo_ids:
        necesarios: set[str] = set()
        for rid in solo_ids:
            necesarios |= _deps_transitivos(por_id, rid, set())
        objetivo = necesarios & habilitados
    else:
        objetivo = habilitados

    if config.debug:
        debug_r = por_id.get("unidades_efectivas_debug")
        if debug_r and debug_r.enabled:
            objetivo.add("unidades_efectivas_debug")

    # Kahn topological sort
    in_degree = {nid: 0 for nid in objetivo}
    grafo: dict[str, list[str]] = {nid: [] for nid in objetivo}

    for nid in objetivo:
        r = por_id[nid]
        for req in r.requires:
            if req in _INSUMOS:
                continue
            if req not in objetivo:
                if req not in por_id:
                    raise ValueError(f"Dependencia '{req}' de '{nid}' no existe en catálogo")
                if not por_id[req].enabled:
                    raise ValueError(
                        f"Reporte '{nid}' requiere '{req}' pero está deshabilitado (enabled: false)"
                    )
                objetivo.add(req)
                in_degree[req] = in_degree.get(req, 0)
                grafo.setdefault(req, [])
            grafo[req].append(nid)
            in_degree[nid] = in_degree.get(nid, 0) + 1

    # Rebuild in_degree properly
    in_degree = {nid: 0 for nid in objetivo}
    grafo = {nid: [] for nid in objetivo}
    for nid in objetivo:
        for req in por_id[nid].requires:
            if req in _INSUMOS or req not in objetivo:
                continue
            grafo[req].append(nid)
            in_degree[nid] += 1

    cola = deque([n for n in objetivo if in_degree[n] == 0])
    orden: list[str] = []
    while cola:
        n = cola.popleft()
        orden.append(n)
        for m in grafo.get(n, []):
            in_degree[m] -= 1
            if in_degree[m] == 0:
                cola.append(m)

    if len(orden) != len(objetivo):
        raise ValueError("Ciclo detectado en dependencias de reportes")

    return orden


def insumos_requeridos(config: AppConfig, report_ids: set[str]) -> set[str]:
    por_id = {r.id: r for r in config.reportes}
    insumos: set[str] = set()
    for rid in report_ids:
        r = por_id.get(rid)
        if r:
            for dep in r.requires:
                if dep in _INSUMOS:
                    insumos.add(dep)
        for req in _deps_transitivos(por_id, rid, set()):
            r = por_id.get(req)
            if not r:
                continue
            for dep in r.requires:
                if dep in _INSUMOS:
                    insumos.add(dep)
    return insumos
