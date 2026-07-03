"""Tests de consolidación por unidad con nombres desde Google Workspace."""
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.fge_reporte.organigrama.gw_join import _nombre_gw, consolidar_unidades


class TestNombreGw(unittest.TestCase):
    def test_nombre_completo(self):
        row = {"first_name_gw": "Carlos", "last_name_gw": "Barrera"}
        self.assertEqual(_nombre_gw(row), "Carlos Barrera")

    def test_sin_nombre(self):
        row = {"first_name_gw": None, "last_name_gw": None}
        self.assertIsNone(_nombre_gw(row))


class TestConsolidarUnidadesNombresNominales(unittest.TestCase):
    def setUp(self):
        self.df_por_unidad = pd.DataFrame([{
            "id_renglon": 0,
            "unidad_responsable": "Vicefiscalía de Derechos Humanos",
            "unidad_efectiva": "Unidad Operativa",
            "nivel": "UI",
            "correos_raw": "pvillalobos.vdh@fiscaliamichoacan.gob.mx, otro@fiscaliamichoacan.gob.mx",
            "correos_nominal": "pvillalobos.vdh@fiscaliamichoacan.gob.mx; otro@fiscaliamichoacan.gob.mx",
            "tiene_correo_area": False,
            "solo_nominal": True,
        }])

        self.df_correos_gw = pd.DataFrame([
            {
                "id_renglon": 0,
                "email": "pvillalobos.vdh@fiscaliamichoacan.gob.mx",
                "clasificacion": "nominal",
                "first_name_gw": "Pedro",
                "last_name_gw": "Villalobos",
                "en_gw": True,
            },
            {
                "id_renglon": 0,
                "email": "otro@fiscaliamichoacan.gob.mx",
                "clasificacion": "nominal",
                "first_name_gw": None,
                "last_name_gw": None,
                "en_gw": False,
            },
        ])

    def test_agrega_nombres_nominales_con_match_gw(self):
        result = consolidar_unidades(self.df_correos_gw, self.df_por_unidad)
        self.assertEqual(result.loc[0, "nombres_nominales"], "Pedro Villalobos")

    def test_unidad_sin_nominales_deja_vacio(self):
        df_correos = self.df_correos_gw[self.df_correos_gw["clasificacion"] == "area"].copy()
        if df_correos.empty:
            df_correos = pd.DataFrame([{
                "id_renglon": 0,
                "email": "area@fiscaliamichoacan.gob.mx",
                "clasificacion": "area",
                "first_name_gw": None,
                "last_name_gw": None,
                "en_gw": True,
            }])
        df_unidad = self.df_por_unidad.copy()
        df_unidad.loc[0, "solo_nominal"] = False
        df_unidad.loc[0, "tiene_correo_area"] = True
        result = consolidar_unidades(df_correos, df_unidad)
        self.assertEqual(result.loc[0, "nombres_nominales"], "")


if __name__ == "__main__":
    unittest.main()
