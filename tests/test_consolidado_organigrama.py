"""Tests del consolidado de organigrama v4."""
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.fge_reporte.organigrama.consolidado.estructura import (
    _es_fila_resumen,
    extraer_estructura_json,
    leer_filas,
    normalizar_email_institucional,
)
from src.fge_reporte.organigrama.consolidado.generador import (
    calcular_stats_correos,
    construir_filas_v4,
    validar_filas,
)
from src.fge_reporte.organigrama.hierarchy import enriquecer_unidades, resolver_unidad_efectiva
from src.fge_reporte.organigrama.loader import cargar_organigrama

ESTRUCTURA_INPUTS = ROOT / "inputs/FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx"
ESTRUCTURA_TMP = (
    ROOT / "tmp/Excel_Data_Integration/Uploads/FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx"
)
TOTAL_REGISTROS_ESPERADO = 240


def _estructura_disponible() -> Path | None:
    for ruta in (ESTRUCTURA_INPUTS, ESTRUCTURA_TMP):
        if ruta.exists():
            return ruta
    return None


class TestFilaResumen(unittest.TestCase):
    def test_detecta_totales_con_texto_completo(self):
        self.assertTrue(_es_fila_resumen({
            "unidad_responsable": "12 UNIDADES RESPONSABLES",
            "unidad_ejecutora": "59 UNIDADES EJECUTORAS",
        }))

    def test_detecta_totales_aunque_cambie_el_numero(self):
        self.assertTrue(_es_fila_resumen({
            "unidad_responsable": "15 UNIDADES RESPONSABLES",
            "unidad_ejecutora": "70 UNIDADES EJECUTORAS",
        }))

    def test_no_marca_unidad_real(self):
        self.assertFalse(_es_fila_resumen({
            "unidad_responsable": "ORGANO INTERNO DE CONTROL",
            "unidad_ejecutora": "DIRECCION DE TRANSPARENCIA",
        }))


class TestVerificacionCorreos(unittest.TestCase):
    def test_verifica_todos_los_correos_del_renglon(self):
        estructura = {
            "registros_planos": [{
                "unidad_responsable": "UR",
                "unidad_ejecutora": "UE",
                "unidad_informante": "UI Ambiente",
                "unidad_final": None,
                "nombre": "Fabiola",
                "apellido_paterno": "Rosas",
                "apellido_materno": "Espinoza",
                "nivel_renglon": "UI",
                "correo": "delitos.fma@fiscaliamichoacan.gob.mx",
                "alias": "fsalgado.mp@fiscaliamichoacan.gob.mx",
                "correos_detectados": [
                    "delitos.fma@fiscaliamichoacan.gob.mx",
                    "fsalgado.mp@fiscaliamichoacan.gob.mx",
                ],
            }],
        }
        gw = {
            "delitos.fma@fiscaliamichoacan.gob.mx",
            "fsalgado.mp@fiscaliamichoacan.gob.mx",
        }
        filas = construir_filas_v4(estructura, gw)
        correos = filas[0]["Correos Verificados en Google"]
        self.assertIn("delitos.fma@fiscaliamichoacan.gob.mx", correos)
        self.assertIn("fsalgado.mp@fiscaliamichoacan.gob.mx", correos)

    def test_normaliza_typo_dominio_go_mx(self):
        estructura = {
            "registros_planos": [{
                "unidad_responsable": "UR",
                "unidad_ejecutora": "UE",
                "unidad_informante": "UI Ambiente",
                "unidad_final": None,
                "nombre": None,
                "apellido_paterno": None,
                "apellido_materno": None,
                "nivel_renglon": "UI",
                "correo": "delitos.fma@fiscaliamichoacan.go.mx",
                "alias": None,
                "correos_detectados": ["delitos.fma@fiscaliamichoacan.go.mx"],
            }],
        }
        gw = {"delitos.fma@fiscaliamichoacan.gob.mx"}
        filas = construir_filas_v4(estructura, gw)
        self.assertEqual(
            filas[0]["Correos Verificados en Google"],
            "delitos.fma@fiscaliamichoacan.gob.mx",
        )
        stats = calcular_stats_correos(estructura, gw)
        self.assertEqual(stats["correos_recuperados_normalizacion"], 1)
        self.assertEqual(stats["correos_propuesta_unicos"], 0)

    def test_normalizar_email_institucional_go_mx(self):
        self.assertEqual(
            normalizar_email_institucional("Delitos.FMA@fiscaliamichoacan.go.mx"),
            "delitos.fma@fiscaliamichoacan.gob.mx",
        )


@unittest.skipUnless(_estructura_disponible(), "requiere Excel de estructura")
class TestCasoDelitosFma(unittest.TestCase):
    def test_renglon_medio_ambiente_incluye_ambos_correos(self):
        from src.fge_reporte.common.gw_loader import detectar_user_download
        from src.fge_reporte.organigrama.consolidado.generador import cargar_correos_google

        from config import INPUTS_DIR

        ruta = _estructura_disponible()
        with tempfile.TemporaryDirectory() as tmp:
            documento = extraer_estructura_json(ruta, Path(tmp) / "estructura.json")
        gw = cargar_correos_google(detectar_user_download(INPUTS_DIR, None))
        filas = construir_filas_v4(documento, gw)
        hits = [
            f for f in filas
            if "medio ambiente" in str(f.get("Unidad Informante", "")).lower()
        ]
        self.assertEqual(len(hits), 1)
        correos = hits[0]["Correos Verificados en Google"]
        self.assertIn("delitos.fma@fiscaliamichoacan.gob.mx", correos)
        self.assertIn("fsalgado.mp@fiscaliamichoacan.gob.mx", correos)


@unittest.skipUnless(_estructura_disponible(), "requiere Excel de estructura")
class TestEstructuraCompleteness(unittest.TestCase):
    def test_total_registros(self):
        filas = leer_filas(_estructura_disponible())
        self.assertEqual(len(filas), TOTAL_REGISTROS_ESPERADO)
        self.assertFalse(any(_es_fila_resumen(f) for f in filas))

    def test_extincion_dominio_presente(self):
        filas = leer_filas(_estructura_disponible())
        nombres = [
            str(f.get("unidad_informante") or "") + str(f.get("unidad_final") or "")
            for f in filas
        ]
        self.assertTrue(any("dominio" in n.lower() for n in nombres))


@unittest.skipUnless(_estructura_disponible(), "requiere Excel de estructura")
class TestGeneradorV4SinFiltro(unittest.TestCase):
    def setUp(self):
        with tempfile.TemporaryDirectory() as tmp:
            json_path = Path(tmp) / "estructura.json"
            self.documento = extraer_estructura_json(_estructura_disponible(), json_path)
        self.filas = construir_filas_v4(self.documento, set())

    def test_no_descarta_sin_correo(self):
        self.assertEqual(len(self.filas), TOTAL_REGISTROS_ESPERADO)
        vacias = sum(1 for f in self.filas if not f["Correos Verificados en Google"])
        self.assertGreater(vacias, 0)

    def test_validacion_completa(self):
        stats = validar_filas(self.filas, total_esperado=TOTAL_REGISTROS_ESPERADO)
        self.assertTrue(stats["completo"])
        self.assertTrue(stats["tiene_extincion_dominio"])


class TestHierarchyNivel(unittest.TestCase):
    def setUp(self):
        self.row = {
            "unidad_responsable": "UR Test",
            "unidad_ejecutora": "UE Test",
            "unidad_informante": "UI Test",
            "unidad_final": "UF Test",
        }

    def test_nivel_ui_default(self):
        nombre, nivel = resolver_unidad_efectiva(self.row, "UI")
        self.assertEqual(nombre, "UI Test")
        self.assertEqual(nivel, "UI")

    def test_nivel_uf(self):
        nombre, nivel = resolver_unidad_efectiva(self.row, "UF")
        self.assertEqual(nombre, "UF Test")
        self.assertEqual(nivel, "UF")

    def test_nivel_uf_fallback_ui(self):
        row = {**self.row, "unidad_final": None}
        nombre, nivel = resolver_unidad_efectiva(row, "UF")
        self.assertEqual(nombre, "UI Test")
        self.assertEqual(nivel, "UI")

    def test_enriquecer_unidades_nivel_ue(self):
        df = pd.DataFrame([self.row])
        out = enriquecer_unidades(df, nivel="UE")
        self.assertEqual(out.iloc[0]["unidad_efectiva"], "UE Test")
        self.assertEqual(out.iloc[0]["nivel"], "UE")


@unittest.skipUnless(_estructura_disponible(), "requiere Excel de estructura")
class TestLoaderV4Columnas(unittest.TestCase):
    def setUp(self):
        from src.fge_reporte.organigrama.consolidado.excel_theme import escribir_consolidado_excel
        from src.fge_reporte.organigrama.consolidado.generador import construir_filas_v4

        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)
        documento = extraer_estructura_json(
            _estructura_disponible(),
            self.tmp_path / "estructura.json",
        )
        filas = construir_filas_v4(documento, set())
        self.xlsx = self.tmp_path / "consolidado_v4.xlsx"
        escribir_consolidado_excel(filas, self.xlsx, total_google=0, con_verificados=0)

        generated = self.tmp_path / "generated"
        generated.mkdir()
        self.consolidado = generated / "test_v4.xlsx"
        self.xlsx.replace(self.consolidado)

    def tearDown(self):
        self.tmp.cleanup()

    def test_carga_ocho_columnas(self):
        from unittest.mock import patch

        with patch(
            "src.fge_reporte.organigrama.loader.detectar_archivo_organigrama",
            return_value=self.consolidado,
        ):
            df = cargar_organigrama(self.tmp_path, "test_v4.xlsx", header_row=4)

        self.assertEqual(len(df), TOTAL_REGISTROS_ESPERADO)
        for col in (
            "unidad_responsable", "unidad_ejecutora", "unidad_informante",
            "unidad_final", "nombre", "apellido_paterno", "apellido_materno", "correos_raw",
        ):
            self.assertIn(col, df.columns)


if __name__ == "__main__":
    unittest.main()
