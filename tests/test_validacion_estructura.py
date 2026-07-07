"""Tests de auditoría de estructura FGE."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.fge_reporte.organigrama.consolidado.validacion_estructura import (
    auditar_celda_correo,
    auditar_estructura,
    nombre_columna,
)

CONTEXTO = {
    "unidad_responsable": "UR Test",
    "unidad_ejecutora": "UE Test",
    "unidad_informante": "UI Test",
    "unidad_final": None,
}


class TestNombreColumna(unittest.TestCase):
    def test_correo(self):
        self.assertEqual(nombre_columna(13), "correo")

    def test_alias(self):
        self.assertEqual(nombre_columna(14), "alias")


class TestAuditarCeldaCorreo(unittest.TestCase):
    def test_celda_valida_sin_hallazgos(self):
        hallazgos = auditar_celda_correo(
            10, "correo",
            "a@fiscaliamichoacan.gob.mx, b@fiscaliamichoacan.gob.mx",
            CONTEXTO,
        )
        codigos = {h["codigo"] for h in hallazgos}
        self.assertNotIn("separador_faltante", codigos)
        self.assertNotIn("dominio_typo", codigos)

    def test_dominio_typo_go_mx(self):
        hallazgos = auditar_celda_correo(
            10, "correo",
            "delitos.fma@fiscaliamichoacan.go.mx",
            CONTEXTO,
        )
        typos = [h for h in hallazgos if h["codigo"] == "dominio_typo"]
        self.assertEqual(len(typos), 1)
        self.assertEqual(typos[0]["valor_sugerido"], "delitos.fma@fiscaliamichoacan.gob.mx")

    def test_separador_faltante(self):
        hallazgos = auditar_celda_correo(
            10, "correo",
            "a@fiscaliamichoacan.gob.mx b@fiscaliamichoacan.gob.mx",
            CONTEXTO,
        )
        sep = [h for h in hallazgos if h["codigo"] == "separador_faltante"]
        self.assertEqual(len(sep), 1)
        self.assertIn(",", sep[0]["valor_sugerido"])

    def test_propuesta_sin_gw(self):
        hallazgos = auditar_celda_correo(
            10, "correo",
            "propuesta@fiscaliamichoacan.gob.mx",
            CONTEXTO,
            correos_gw=set(),
        )
        prop = [h for h in hallazgos if h["codigo"] == "propuesta_sin_gw"]
        self.assertEqual(len(prop), 1)

    def test_recuperable_normalizacion(self):
        hallazgos = auditar_celda_correo(
            10, "correo",
            "delitos.fma@fiscaliamichoacan.go.mx",
            CONTEXTO,
            correos_gw={"delitos.fma@fiscaliamichoacan.gob.mx"},
        )
        codigos = {h["codigo"] for h in hallazgos}
        self.assertIn("dominio_typo", codigos)
        self.assertIn("recuperable_normalizacion", codigos)

    def test_correo_malformado(self):
        hallazgos = auditar_celda_correo(
            10, "correo", "esto@ no-es-correo", CONTEXTO,
        )
        self.assertTrue(any(h["codigo"] == "correo_malformado" for h in hallazgos))

    def test_acento_en_correo_no_reporta_propuesta_falsa(self):
        hallazgos = auditar_celda_correo(
            3, "correo",
            "secretaríaparticular@fiscaliamichoacan.gob.mx",
            CONTEXTO,
            correos_gw=set(),
        )
        codigos = {h["codigo"] for h in hallazgos}
        self.assertIn("caracter_invalido_correo", codigos)
        self.assertNotIn("propuesta_sin_gw", codigos)
        invalido = next(h for h in hallazgos if h["codigo"] == "caracter_invalido_correo")
        self.assertEqual(
            invalido["valor_sugerido"],
            "secretariaparticular@fiscaliamichoacan.gob.mx",
        )


class TestAuditarDuplicadoColumnas(unittest.TestCase):
    def test_duplicado_correo_y_alias(self):
        from src.fge_reporte.organigrama.consolidado.validacion_estructura import (
            _auditar_duplicado_columnas,
        )

        hallazgos = _auditar_duplicado_columnas(
            10,
            "dup@fiscaliamichoacan.gob.mx",
            "dup@fiscaliamichoacan.gob.mx",
            CONTEXTO,
        )
        self.assertEqual(len(hallazgos), 1)
        self.assertEqual(hallazgos[0]["codigo"], "correo_duplicado_columnas")


ESTRUCTURA_INPUTS = ROOT / "inputs/organigrama/FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx"
ESTRUCTURA_TMP = (
    ROOT / "tmp/Excel_Data_Integration/Uploads/FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx"
)


@unittest.skipUnless(
    ESTRUCTURA_INPUTS.exists() or ESTRUCTURA_TMP.exists(),
    "requiere Excel de estructura",
)
class TestAuditarEstructuraIntegracion(unittest.TestCase):
    def test_genera_reporte_con_propuestas(self):
        ruta = ESTRUCTURA_INPUTS if ESTRUCTURA_INPUTS.exists() else ESTRUCTURA_TMP
        doc = auditar_estructura(ruta, correos_gw=set())
        self.assertIn("metadatos", doc)
        self.assertIn("errores", doc)
        self.assertGreater(doc["metadatos"]["total_hallazgos"], 0)
        self.assertIn("propuesta_sin_gw", doc["metadatos"]["por_codigo"])


if __name__ == "__main__":
    unittest.main()
