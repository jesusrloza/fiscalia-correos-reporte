"""Registro de handlers de reportes."""
from __future__ import annotations

from src.fge_reporte.reports.handlers import HANDLERS


def obtener_handler(report_id: str):
    if report_id not in HANDLERS:
        raise KeyError(f"No hay handler registrado para reporte '{report_id}'")
    return HANDLERS[report_id]
