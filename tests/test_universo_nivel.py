"""Tests del universo de reporte según nivel jerárquico."""
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.fge_reporte.organigrama.consolidado.estructura import leer_filas
from src.fge_reporte.organigrama.hierarchy import filtrar_universo_nivel
from src.fge_reporte.organigrama.analyzer import metricas_cobertura_area

ESTRUCTURA_INPUTS = ROOT / "inputs/organigrama/FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx"
ESTRUCTURA_TMP = (
    ROOT / "tmp/Excel_Data_Integration/Uploads/FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx"
)
TOTAL_REGISTROS_ESPERADO = 240


def _estructura_disponible() -> Path | None:
    for ruta in (ESTRUCTURA_INPUTS, ESTRUCTURA_TMP):
        if ruta.exists():
            return ruta
    return None


@unittest.skipUnless(_estructura_disponible(), "requiere Excel de estructura")
class TestNivelRenglonExtraccion(unittest.TestCase):
    def setUp(self):
        self.filas = leer_filas(_estructura_disponible())

    def test_total_registros(self):
        self.assertEqual(len(self.filas), TOTAL_REGISTROS_ESPERADO)

    def test_distribucion_uf(self):
        conteo = {}
        for f in self.filas:
            nr = f["nivel_renglon"]
            conteo[nr] = conteo.get(nr, 0) + 1
        self.assertGreater(conteo.get("UF", 0), 50)
        self.assertEqual(sum(conteo.values()), TOTAL_REGISTROS_ESPERADO)

    def test_extincion_dominio_no_es_uf(self):
        dominio = [
            f for f in self.filas
            if "dominio" in str(f.get("unidad_informante", "")).lower()
        ]
        self.assertTrue(dominio)
        self.assertNotEqual(dominio[0]["nivel_renglon"], "UF")


class TestFiltrarUniversoNivel(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame([
            {"id_renglon": 0, "nivel_renglon": "UR", "tiene_correo_area": True, "solo_nominal": False},
            {"id_renglon": 1, "nivel_renglon": "UE", "tiene_correo_area": False, "solo_nominal": False},
            {"id_renglon": 2, "nivel_renglon": "UI", "tiene_correo_area": True, "solo_nominal": False},
            {"id_renglon": 3, "nivel_renglon": "UF", "tiene_correo_area": False, "solo_nominal": False},
        ])

    def test_universo_ui_excluye_uf(self):
        filtrado = filtrar_universo_nivel(self.df, "UI")
        self.assertEqual(len(filtrado), 3)
        self.assertNotIn("UF", set(filtrado["nivel_renglon"]))

    def test_universo_uf_incluye_todo(self):
        self.assertEqual(len(filtrar_universo_nivel(self.df, "UF")), 4)

    def test_metricas_sobre_universo_filtrado(self):
        filtrado = filtrar_universo_nivel(self.df, "UI")
        m = metricas_cobertura_area(filtrado)
        self.assertEqual(m["total_unidades"], 3)
        self.assertEqual(m["con_correo_area"], 2)


class TestRetrocompatV3(unittest.TestCase):
    def test_sin_nivel_renglon_todas_entran_ui(self):
        df = pd.DataFrame([
            {"id_renglon": 0, "tiene_correo_area": True, "solo_nominal": False},
            {"id_renglon": 1, "tiene_correo_area": False, "solo_nominal": False},
        ])
        filtrado = filtrar_universo_nivel(df, "UI")
        self.assertEqual(len(filtrado), 2)


if __name__ == "__main__":
    unittest.main()
