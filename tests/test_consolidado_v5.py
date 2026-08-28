"""Tests del consolidado de organigrama v5."""
import unittest

from src.fge_reporte.organigrama.consolidado_v5.expansion import (
    expandir_desde_gw,
    recargar_config,
    region_desde_local,
)
from src.fge_reporte.organigrama.consolidado_v5.generador import construir_filas_v5, partir_correos
from src.fge_reporte.organigrama.consolidado_v5.ids import asignar_ids_arbol
from src.fge_reporte.organigrama.consolidado_v5.limpieza import (
    es_conteo_unidades,
    limpiar_nombre_unidad,
    vaciar_si_conteo,
)


class TestLimpieza(unittest.TestCase):
    def test_quita_nota_numerica_conserva_acronimo(self):
        limpio = limpiar_nombre_unidad(
            "CENTRO DE JUSTICIA INTEGRAL PARA LAS MUJERES(CJIM) (3) ***"
        )
        self.assertIn("CJIM", limpio)
        self.assertNotIn("(3)", limpio)
        self.assertNotIn("***", limpio)

    def test_vacia_conteo_ue_conserva_nombre(self):
        self.assertTrue(es_conteo_unidades(5))
        self.assertTrue(es_conteo_unidades("4.0"))
        self.assertIsNone(vaciar_si_conteo(5))
        self.assertEqual(vaciar_si_conteo("Dirección General Jurídica"), "Dirección General Jurídica")


class TestPartirCorreos(unittest.TestCase):
    def test_separa_verificados_y_propuestas(self):
        v2 = [
            "juridico@fiscaliamichoacan.gob.mx",
            "propuesta.area@fiscaliamichoacan.gob.mx",
        ]
        gw = {"juridico@fiscaliamichoacan.gob.mx"}
        verif, prop = partir_correos(v2, gw)
        self.assertEqual(verif, ["juridico@fiscaliamichoacan.gob.mx"])
        self.assertEqual(prop, ["propuesta.area@fiscaliamichoacan.gob.mx"])


class TestIdsArbol(unittest.TestCase):
    def test_ids_ordenables_por_jerarquia(self):
        filas = [
            {"unidad_responsable": "UR A", "unidad_ejecutora": None, "unidad_informante": None,
             "unidad_final": None, "nivel_renglon": "UR"},
            {"unidad_responsable": "UR A", "unidad_ejecutora": "UE 1", "unidad_informante": None,
             "unidad_final": None, "nivel_renglon": "UE"},
            {"unidad_responsable": "UR A", "unidad_ejecutora": "UE 1", "unidad_informante": "UI 1",
             "unidad_final": None, "nivel_renglon": "UI"},
            {"unidad_responsable": "UR B", "unidad_ejecutora": None, "unidad_informante": None,
             "unidad_final": None, "nivel_renglon": "UR"},
        ]
        out = asignar_ids_arbol(filas)
        ids = [f["id"] for f in out]
        self.assertEqual(ids, ["01", "01.01", "01.01.01", "02"])
        self.assertEqual(sorted(ids), ids)

    def test_hermanas_regionales_tienen_id_distinto(self):
        filas = [
            {"unidad_responsable": "UR", "unidad_ejecutora": "CJIM", "unidad_informante": "Acceso",
             "unidad_final": None, "region": "Morelia", "nivel_renglon": "UI"},
            {"unidad_responsable": "UR", "unidad_ejecutora": "CJIM", "unidad_informante": "Acceso",
             "unidad_final": None, "region": "Uruapan", "nivel_renglon": "UI"},
        ]
        out = asignar_ids_arbol(filas)
        self.assertEqual([f["id"] for f in out], ["01.01.01", "01.01.02"])

    def test_desambigua_ids_repetidos(self):
        filas = [
            {"unidad_responsable": "UR", "unidad_ejecutora": None, "unidad_informante": None,
             "unidad_final": None, "region": "Morelia", "nivel_renglon": "UR"},
            {"unidad_responsable": "UR", "unidad_ejecutora": None, "unidad_informante": None,
             "unidad_final": None, "region": "Uruapan", "nivel_renglon": "UR"},
        ]
        ids = [f["id"] for f in asignar_ids_arbol(filas)]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(any("~" in i for i in ids))


class TestRegionYExpansion(unittest.TestCase):
    def test_region_desde_local(self):
        self.assertEqual(region_desde_local("dpi.lazaro"), "Lázaro Cárdenas")
        self.assertEqual(region_desde_local("cjimmorelia"), "Morelia")
        self.assertEqual(region_desde_local("justicia.cjim.uruapan"), "Uruapan")
        self.assertIsNone(region_desde_local("cjim"))

    def test_expande_cjim_regional_si_existe_en_gw(self):
        filas = [{
            "unidad_responsable": "Vicefiscalía de Derechos Humanos",
            "unidad_ejecutora": "Centro de Justicia Integral para las Mujeres (CJIM)",
            "unidad_informante": None,
            "unidad_final": None,
            "region": "Morelia",
            "nivel_renglon": "UE",
            "correos_v2": ["cjim@fiscaliamichoacan.gob.mx"],
            "correos_verificados": ["cjim@fiscaliamichoacan.gob.mx"],
            "propuestas": [],
            "origen": "V2 principal",
        }]
        gw = {
            "cjim@fiscaliamichoacan.gob.mx",
            "cjimmorelia@fiscaliamichoacan.gob.mx",
            "justicia.cjim.uruapan@fiscaliamichoacan.gob.mx",
            "svaldez.cjim@fiscaliamichoacan.gob.mx",
        }
        extras = expandir_desde_gw(filas, gw)
        emails = {e["correos_verificados"][0] for e in extras}
        self.assertIn("cjimmorelia@fiscaliamichoacan.gob.mx", emails)
        self.assertIn("justicia.cjim.uruapan@fiscaliamichoacan.gob.mx", emails)
        self.assertNotIn("svaldez.cjim@fiscaliamichoacan.gob.mx", emails)
        self.assertTrue(all(e.get("origen") == "inferido_GW" for e in extras))
        self.assertTrue(all(not e.get("nombre") for e in extras))


class TestAnclaTerritorial(unittest.TestCase):
    """inferido_GW no debe colgarse de fiscalías especializadas."""

    def setUp(self):
        recargar_config()

    def _filas_v2(self):
        return [
            {
                "unidad_responsable": "Fiscalía Especializada en el Combate a la Corrupción",
                "unidad_ejecutora": "Unidad de Litigación",
                "unidad_informante": None,
                "unidad_final": None,
                "region": None,
                "nivel_renglon": "UE",
                "correos_v2": ["litigacion@fiscaliamichoacan.gob.mx"],
                "correos_verificados": ["litigacion@fiscaliamichoacan.gob.mx"],
                "propuestas": [],
                "origen": "V2 principal",
            },
            {
                "unidad_responsable": "Vicefiscalía de Operaciones y Coordinación Territorial",
                "unidad_ejecutora": "Fiscalía Regional de Morelia",
                "unidad_informante": "Litigación",
                "unidad_final": None,
                "region": "Morelia",
                "nivel_renglon": "UI",
                "correos_v2": ["litigacion.morelia@fiscaliamichoacan.gob.mx"],
                "correos_verificados": ["litigacion.morelia@fiscaliamichoacan.gob.mx"],
                "propuestas": [],
                "origen": "V2 principal",
            },
            {
                "unidad_responsable": "Vicefiscalía de Operaciones y Coordinación Territorial",
                "unidad_ejecutora": "Fiscalía Regional de Uruapan",
                "unidad_informante": None,
                "unidad_final": None,
                "region": "Uruapan",
                "nivel_renglon": "UE",
                "correos_v2": ["fiscaliauruapan@fiscaliamichoacan.gob.mx"],
                "correos_verificados": ["fiscaliauruapan@fiscaliamichoacan.gob.mx"],
                "propuestas": [],
                "origen": "V2 principal",
            },
        ]

    def test_litigacion_regional_no_hereda_corrupcion(self):
        gw = {
            "litigacion@fiscaliamichoacan.gob.mx",
            "litigacion.morelia@fiscaliamichoacan.gob.mx",
            "litigacion.uruapan@fiscaliamichoacan.gob.mx",
        }
        extras = expandir_desde_gw(self._filas_v2(), gw)
        uruapan = [
            e for e in extras
            if any("litigacion.uruapan" in c for c in (e.get("correos_verificados") or []))
        ]
        self.assertEqual(len(uruapan), 1)
        ur = (uruapan[0].get("unidad_responsable") or "").lower()
        ue = (uruapan[0].get("unidad_ejecutora") or "").lower()
        self.assertIn("territorial", ur)
        self.assertNotIn("corrupcion", ur)
        self.assertIn("uruapan", ue)
        self.assertIn("regional", ue)

    def test_dpi_regional_va_a_fiscalia_regional(self):
        filas = self._filas_v2() + [{
            "unidad_responsable": "Vicefiscalía de Inteligencia e Invest. Criminal",
            "unidad_ejecutora": "Coordinación de Policía de Investigación",
            "unidad_informante": None,
            "unidad_final": None,
            "region": None,
            "nivel_renglon": "UE",
            "correos_v2": ["policiainvestigacion@fiscaliamichoacan.gob.mx"],
            "correos_verificados": ["policiainvestigacion@fiscaliamichoacan.gob.mx"],
            "propuestas": [],
            "origen": "V2 principal",
        }]
        gw = {
            "policiainvestigacion@fiscaliamichoacan.gob.mx",
            "dpi.uruapan@fiscaliamichoacan.gob.mx",
            "dpi.femicidios@fiscaliamichoacan.gob.mx",
        }
        extras = expandir_desde_gw(filas, gw)
        por_mail = {e["correos_verificados"][0]: e for e in extras}
        regional = por_mail["dpi.uruapan@fiscaliamichoacan.gob.mx"]
        self.assertIn("territorial", (regional.get("unidad_responsable") or "").lower())
        self.assertIn("uruapan", (regional.get("unidad_ejecutora") or "").lower())
        especial = por_mail["dpi.femicidios@fiscaliamichoacan.gob.mx"]
        ue_esp = especial.get("unidad_ejecutora") or ""
        self.assertIn("investigaci", ue_esp.lower())


class TestConstruirFilasV5(unittest.TestCase):
    def test_renglon_sin_ue_conteo_se_conserva(self):
        filas_v2 = [{
            "unidad_responsable": "Dirección General Jurídica y de Derechos Humanos",
            "unidad_ejecutora": None,
            "unidad_informante": None,
            "unidad_final": None,
            "region": None,
            "nombre": "Mario Alberto",
            "apellido_paterno": "Sánchez",
            "apellido_materno": "Lara",
            "nivel_renglon": "UR",
            "correos_v2": ["juridico@fiscaliamichoacan.gob.mx"],
            "origen": "V2 principal",
        }]
        gw = {"juridico@fiscaliamichoacan.gob.mx"}
        out = construir_filas_v5(filas_v2, gw)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["correos_verificados"], ["juridico@fiscaliamichoacan.gob.mx"])
        self.assertEqual(out[0]["nombre"], "Mario Alberto")
        self.assertTrue(out[0]["id"])

    def test_expande_stem_regional_carpetas(self):
        filas_v2 = [{
            "unidad_responsable": "Fiscalía Regional",
            "unidad_ejecutora": "Fiscalía Regional de Morelia",
            "unidad_informante": "Carpetas de Investigación",
            "unidad_final": None,
            "region": "Morelia",
            "nombre": None,
            "apellido_paterno": None,
            "apellido_materno": None,
            "nivel_renglon": "UI",
            "correos_v2": ["carpetas.morelia@fiscaliamichoacan.gob.mx"],
            "origen": "V2 principal",
        }]
        gw = {
            "carpetas.morelia@fiscaliamichoacan.gob.mx",
            "carpetas.jiquilpan@fiscaliamichoacan.gob.mx",
        }
        out = construir_filas_v5(filas_v2, gw)
        emails = set()
        for f in out:
            emails.update(f.get("correos_verificados") or [])
        self.assertIn("carpetas.jiquilpan@fiscaliamichoacan.gob.mx", emails)
        jiquilpan = [
            f for f in out
            if any("jiquilpan" in c for c in (f.get("correos_verificados") or []))
        ]
        self.assertEqual(jiquilpan[0]["origen"], "inferido_GW")
        self.assertEqual(jiquilpan[0]["region"], "Jiquilpan")
        self.assertIn("jiquilpan", (jiquilpan[0].get("unidad_ejecutora") or "").lower())
        self.assertNotIn("corrupcion", (jiquilpan[0].get("unidad_responsable") or "").lower())


class TestReporteIndependiente(unittest.TestCase):
    def test_v5_en_catalogo_sin_bloquear_v4(self):
        from src.fge_reporte.core.config_loader import cargar_config

        config = cargar_config()
        ids = {r.id for r in config.reportes}
        self.assertIn("consolidado_organigrama_v5", ids)
        org = config.reporte_por_id("organigrama_clasificados")
        self.assertIn("consolidado_organigrama", org.requires)
        self.assertNotIn("consolidado_organigrama_v5", org.requires)


if __name__ == "__main__":
    unittest.main()
