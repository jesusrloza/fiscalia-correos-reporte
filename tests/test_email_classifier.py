"""Tests de regresión del clasificador área vs. nominal."""
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import INPUTS_DIR
from src.fge_reporte.common.gw_loader import cargar_user_download, preparar_nombres_user_download
from src.fge_reporte.organigrama.email_classifier import (
    clasificar_correo,
    clasificar_display_name,
    construir_indice_nominales_gw,
    construir_variantes_nominales,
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
        df_org = cargar_organigrama(INPUTS_DIR, None)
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


def _clasificar(local: str, indice=None, tokens=None):
    return clasificar_correo(local, indice or {}, tokens or {"morelia", "periciales", "zamora"})


def test_prefijo_persona_con_etiquetas_es_nominal():
    for local in (
        "a.navarro.mp",
        "a.ibarra.mp",
        "a.navarro.sp",
        "a.robles.sp",
        "rfuentes.policia.uecs",
        "amedina.periciales",
        "acastillo.periciales",
        "lmontoya.mp.morelia",
        "fbecerra.mp.morelia",
        "esandoval.dpc.inteligencia",
        "mario.delao.r",
        "jmontes.victimas",
        "cgvillegas.mp",
    ):
        clasificacion, _, _ = _clasificar(local)
        assert clasificacion == "nominal", local


def test_unidades_falsamente_nominales_son_area():
    for local in (
        "homicidios",
        "sipoa",
        "bodega.evidencias.coalcoman",
        "bodega.evidencias.uruapan",
        "cjimmorelia",
        "cjimzamora",
        "cjimuruapan",
        "multimedia",
        "contenidos",
        "dir.determinaciones.vai",
        "servicio.profesional.ic",
        "normatividad.dj",
        "viic.ai",
        "viic.aic",
        "criminalistica.sp",
        "datosconservados.fd",
        "empoderamiento.cjim",
        "oficios.morelia",
        "quimicagenetica.sp",
        "escenascrimen.sp",
        "identificacion.fallecidos.fd",
    ):
        clasificacion, _, _ = _clasificar(local)
        assert clasificacion == "area", local


def test_area_primer_segmento_institucional():
    for local in (
        "carpetas.zamora",
        "fiscalia.zamora",
        "juridica.normativa.fa",
        "zamora",
        "adquisiciones",
        "denunciasenlinea",
        "droe",
        "vinculacion",
    ):
        indice = {"droe": "x"} if local != "droe" else {}
        if local == "droe":
            clasificacion, _, regla = clasificar_correo(local, {}, set())
            assert clasificacion == "area"
            assert regla == "excepcion_manual_validada"
        else:
            clasificacion, _, _ = _clasificar(local)
            assert clasificacion == "area", local


def test_variantes_inicial_punto_apellido_y_particulas():
    vars_navarro = construir_variantes_nominales("Alejandra", "Navarro Ruiz")
    assert "a.navarro" in vars_navarro
    assert "a.navarro.mp" in vars_navarro
    vars_delao = construir_variantes_nominales("Mario Ernesto", "De La O Ruiz")
    assert "mario.delao" in vars_delao
    assert "mario.delao.r" in vars_delao


def test_display_institucional_no_es_persona():
    tokens = {"fiscaliaregionalzamora", "zamora"}
    assert clasificar_display_name("Adquisiciones", "FGE", tokens) == "area"
    assert clasificar_display_name("Denuncia", "en Línea", tokens) == "area"
    assert clasificar_display_name("Cloud-Sec-AV", "Service Admin", tokens) == "area"
    assert clasificar_display_name("María", "Zamora", tokens) == "persona"
    assert clasificar_display_name("Fiscalía Regional", "Zamora", tokens) == "area"


if __name__ == "__main__":
    unittest.main()
