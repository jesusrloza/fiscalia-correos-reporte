"""Tests del motor de políticas."""
import json
from pathlib import Path

from src.fge_reporte.politicas.analyzer import cargar_politicas


def test_cargar_politicas_tiene_cuatro_reglas():
    reglas = cargar_politicas()
    assert len(reglas) >= 4
    ids = {r["id"] for r in reglas}
    assert "prof_especializado_con_correo" in ids
    assert "max_un_correo_nominal" in ids
    assert "max_un_correo_area_por_unidad" in ids
    assert "titular_requiere_area_y_nominal" in ids


def test_politicas_json_valido():
    path = Path(__file__).resolve().parents[1] / "config" / "politicas_correo.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert "reglas" in data
    for regla in data["reglas"]:
        assert "id" in regla
        assert "descripcion" in regla
