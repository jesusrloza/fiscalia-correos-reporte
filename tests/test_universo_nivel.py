"""Tests del universo de reporte según nivel jerárquico."""
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.fge_reporte.organigrama.hierarchy import filtrar_universo_nivel
from src.fge_reporte.organigrama.analyzer import metricas_cobertura_area
from src.fge_reporte.organigrama.loader import cargar_organigrama

ORGANIGRAMA_V5 = ROOT / "inputs/organigrama/FGE_Correos_Organigrama_Consolidado_v5.xlsx"


@unittest.skipUnless(ORGANIGRAMA_V5.exists(), "requiere catálogo organigrama v5")
class TestCargaOrganigramaV5(unittest.TestCase):
    def setUp(self):
        self.df = cargar_organigrama(ruta=ORGANIGRAMA_V5)

    def test_tiene_renglones_y_niveles(self):
        self.assertGreater(len(self.df), 0)
        self.assertIn("UF", set(self.df["nivel_renglon"]))
        self.assertIn("propuestas", self.df.columns)
        self.assertIn("correos_raw", self.df.columns)

    def test_no_asume_conteo_fijo(self):
        self.assertGreater(len(self.df), 50)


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
