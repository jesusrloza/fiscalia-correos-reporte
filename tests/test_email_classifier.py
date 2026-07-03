"""Tests de regresión del clasificador área vs. nominal."""
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import INPUTS_DIR, ORGANIGRAMA_HEADER_ROW
from src.fge_reporte.common.gw_loader import cargar_user_download, preparar_nombres_user_download
from src.fge_reporte.organigrama.email_classifier import (
    clasificar_correo,
    construir_indice_nominales_gw,
    tokens_unidad_organigrama,
)
from src.fge_reporte.organigrama.loader import cargar_organigrama

FIXTURE = Path(__file__).parent / "fixtures" / "clasificacion_revision_manual.csv"


def _inputs_disponibles() -> bool:
    if not INPUTS_DIR.is_dir():
        return False
    archivos = [f for f in INPUTS_DIR.glob("*") if f.is_file() and not f.name.startswith("~$")]
    return len(archivos) >= 2


@unittest.skipUnless(_inputs_disponibles(), "Requiere archivos en inputs/")
@unittest.skipUnless(FIXTURE.exists(), "Requiere fixture de revisión manual")
class TestClasificacionRevisionManual(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        df_gw = preparar_nombres_user_download(cargar_user_download(INPUTS_DIR, None))
        df_org = cargar_organigrama(INPUTS_DIR, None, ORGANIGRAMA_HEADER_ROW)
        cls.indice = construir_indice_nominales_gw(df_gw)
        cls.tokens = tokens_unidad_organigrama(df_org)
        cls.fixture = pd.read_csv(FIXTURE)

    def test_excepcion_droe_es_area(self):
        clasificacion, confianza, regla = clasificar_correo("droe", self.indice, self.tokens)
        self.assertEqual(clasificacion, "area")
        self.assertEqual(regla, "excepcion_manual_validada")
        self.assertEqual(confianza, "alta")

    def test_sin_regresiones_en_nominales_confirmados(self):
        nominales = self.fixture[self.fixture["esperado"] == "nominal"]
        for _, row in nominales.iterrows():
            local = row["email"].split("@")[0].lower()
            with self.subTest(email=row["email"]):
                clasificacion, _, _ = clasificar_correo(local, self.indice, self.tokens)
                self.assertEqual(clasificacion, "nominal")

    def test_precision_fixture_revision_manual(self):
        aciertos = 0
        for _, row in self.fixture.iterrows():
            local = row["email"].split("@")[0].lower()
            clasificacion, _, _ = clasificar_correo(local, self.indice, self.tokens)
            if clasificacion == row["esperado"]:
                aciertos += 1
        precision = aciertos / len(self.fixture)
        self.assertGreaterEqual(precision, 0.95, f"Precisión {precision:.1%} por debajo del 95%")


if __name__ == "__main__":
    unittest.main()
