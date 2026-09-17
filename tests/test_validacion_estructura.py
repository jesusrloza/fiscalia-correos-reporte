"""Tests de auditoría del catálogo de organigrama v5."""
import sys
import unittest
from pathlib import Path

from openpyxl import Workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.fge_reporte.organigrama.validacion import auditar_celda_correo, auditar_estructura

CONTEXTO = {
    "unidad_responsable": "UR Test",
    "unidad_ejecutora": "UE Test",
    "unidad_informante": "UI Test",
    "unidad_final": None,
}

ENCABEZADOS_V5 = [
    "ID", "Unidad Responsable", "Unidad Ejecutora", "Unidad Informante", "Unidad Final",
    "Región", "Nombre(s)", "Ap. Paterno", "Ap. Materno", "Nivel Renglón",
    "Correos Verificados en Google", "Propuestas", "Origen",
]


class TestAuditarCeldaCorreo(unittest.TestCase):
    def test_celda_valida_sin_hallazgos(self):
        hallazgos = auditar_celda_correo(
            10, "correos_raw",
            "a@fiscaliamichoacan.gob.mx, b@fiscaliamichoacan.gob.mx",
            CONTEXTO,
        )
        codigos = {h["codigo"] for h in hallazgos}
        self.assertNotIn("separador_faltante", codigos)
        self.assertNotIn("dominio_typo", codigos)

    def test_dominio_typo_go_mx(self):
        hallazgos = auditar_celda_correo(
            10, "correos_raw",
            "delitos.fma@fiscaliamichoacan.go.mx",
            CONTEXTO,
        )
        typos = [h for h in hallazgos if h["codigo"] == "dominio_typo"]
        self.assertEqual(len(typos), 1)
        self.assertEqual(typos[0]["valor_sugerido"], "delitos.fma@fiscaliamichoacan.gob.mx")

    def test_separador_faltante(self):
        hallazgos = auditar_celda_correo(
            10, "correos_raw",
            "a@fiscaliamichoacan.gob.mx b@fiscaliamichoacan.gob.mx",
            CONTEXTO,
        )
        sep = [h for h in hallazgos if h["codigo"] == "separador_faltante"]
        self.assertEqual(len(sep), 1)
        self.assertIn(",", sep[0]["valor_sugerido"])

    def test_verificado_ausente_gw(self):
        hallazgos = auditar_celda_correo(
            10, "correos_raw",
            "propuesta@fiscaliamichoacan.gob.mx",
            CONTEXTO,
            correos_gw=set(),
        )
        ausente = [h for h in hallazgos if h["codigo"] == "verificado_ausente_gw"]
        self.assertEqual(len(ausente), 1)

    def test_propuesta_no_reporta_ausente_gw(self):
        hallazgos = auditar_celda_correo(
            10, "propuestas",
            "nuevo@fiscaliamichoacan.gob.mx",
            CONTEXTO,
            correos_gw=set(),
        )
        self.assertFalse(any(h["codigo"] == "verificado_ausente_gw" for h in hallazgos))

    def test_recuperable_normalizacion(self):
        hallazgos = auditar_celda_correo(
            10, "correos_raw",
            "delitos.fma@fiscaliamichoacan.go.mx",
            CONTEXTO,
            correos_gw={"delitos.fma@fiscaliamichoacan.gob.mx"},
        )
        codigos = {h["codigo"] for h in hallazgos}
        self.assertIn("dominio_typo", codigos)
        self.assertIn("recuperable_normalizacion", codigos)

    def test_correo_malformado(self):
        hallazgos = auditar_celda_correo(
            10, "correos_raw", "esto@ no-es-correo", CONTEXTO,
        )
        self.assertTrue(any(h["codigo"] == "correo_malformado" for h in hallazgos))

    def test_acento_en_correo_no_reporta_ausente(self):
        hallazgos = auditar_celda_correo(
            3, "correos_raw",
            "secretaríaparticular@fiscaliamichoacan.gob.mx",
            CONTEXTO,
            correos_gw=set(),
        )
        codigos = {h["codigo"] for h in hallazgos}
        self.assertIn("caracter_invalido_correo", codigos)
        self.assertNotIn("verificado_ausente_gw", codigos)
        invalido = next(h for h in hallazgos if h["codigo"] == "caracter_invalido_correo")
        self.assertEqual(
            invalido["valor_sugerido"],
            "secretariaparticular@fiscaliamichoacan.gob.mx",
        )


class TestAuditarEstructuraV5(unittest.TestCase):
    def test_genera_reporte_sin_conteo_fijo(self):
        import tempfile

        tmp = Path(tempfile.mkdtemp())
        ruta = tmp / "FGE_Correos_Organigrama_Consolidado_v5.xlsx"
        wb = Workbook()
        ws = wb.active
        ws.append(ENCABEZADOS_V5)
        ws.append([
            "01", "Fiscal General", None, None, None, "Morelia",
            "Carlos", "Torres", "Pina", "UR",
            "fiscalgeneral@fiscaliamichoacan.gob.mx", None, "V5",
        ])
        ws.append([
            "01.01", "Fiscal General", "Secretaria", None, None, "Morelia",
            "Ana", "Lopez", "Garcia", "UE",
            None, "secretaria@fiscaliamichoacan.gob.mx", "V5",
        ])
        wb.save(ruta)
        wb.close()

        doc = auditar_estructura(ruta, correos_gw=set())
        self.assertIn("metadatos", doc)
        self.assertEqual(doc["metadatos"]["total_registros"], 2)
        self.assertNotIn("conteo_registros", doc["metadatos"].get("por_codigo", {}))
        self.assertIn("verificado_ausente_gw", doc["metadatos"]["por_codigo"])


if __name__ == "__main__":
    unittest.main()
