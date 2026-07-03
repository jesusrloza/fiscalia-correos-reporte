"""Generación del consolidado de correos de organigrama."""

from src.fge_reporte.organigrama.consolidado.generador import generar_consolidado
from src.fge_reporte.organigrama.consolidado.estructura import extraer_estructura_json

__all__ = ["extraer_estructura_json", "generar_consolidado"]
