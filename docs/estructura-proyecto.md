# Estructura del proyecto

```
fiscalia-correos-reporte/
├── config.py                    # Parámetros globales
├── README.md                    # Guía principal
├── docs/                        # Documentación detallada
├── inputs/                      # Archivos raw (sobrescribir)
│   └── generated/               # Artefactos generados (consolidado v4, JSON)
├── outputs/
│   ├── triada/                  # Salidas del reporte triada
│   └── organigrama/             # Salidas del reporte organigrama
└── src/
    ├── report_triada.py         # [EJECUTABLE] Pipeline triada
    ├── report_organigrama.py    # [EJECUTABLE] Pipeline organigrama
    ├── generar_consolidado_organigrama.py  # [EJECUTABLE] Consolidado v4
    ├── clean_output.py          # [EJECUTABLE] Limpia outputs/
    ├── generar_datos_ejemplo.py # [EJECUTABLE] Datos de prueba triada
    └── fge_reporte/             # Paquete interno (no ejecutar directo)
        ├── common/
        │   ├── gw_loader.py     # Carga User Download
        │   ├── funnel.py        # Embudo y métricas temporales
        │   ├── pdf_theme.py     # Colores y estilos PDF FGE
        │   └── text.py          # Normalización de texto
        ├── triada/
        │   ├── rrhh_loader.py
        │   ├── classifier.py
        │   ├── matcher.py       # Fuzzy matching
        │   ├── analyzer.py
        │   ├── excel_reporter.py
        │   └── pdf_reporter.py
        └── organigrama/
            ├── consolidado/     # Generación consolidado v4
            ├── loader.py
            ├── hierarchy.py
            ├── email_parser.py
            ├── email_classifier.py
            ├── gw_join.py
            ├── analyzer.py
            ├── excel_reporter.py
            └── pdf_reporter.py
```

## Scripts de usuario vs. módulos internos

| Ejecutar directamente | Importar desde código |
|-----------------------|----------------------|
| `src/report_triada.py` | `src.fge_reporte.triada.*` |
| `src/report_organigrama.py` | `src.fge_reporte.organigrama.*` |
| `src/generar_consolidado_organigrama.py` | `src.fge_reporte.organigrama.consolidado.*` |
| `src/clean_output.py` | `src.fge_reporte.common.*` |
| `src/generar_datos_ejemplo.py` | |

## Entry points instalables (`pip install -e .`)

| Comando | Equivalente |
|---------|-------------|
| `fiscalia-reporte` | `report_triada` (alias retrocompatible) |
| `fiscalia-reporte-triada` | `report_triada` |
| `fiscalia-reporte-organigrama` | `report_organigrama` |
| `fiscalia-generar-consolidado-organigrama` | `generar_consolidado_organigrama` |
| `fiscalia-clean-output` | `clean_output` |

## Agregar un tercer reporte

1. Crear subpaquete en `src/fge_reporte/<nuevo>/`
2. Reutilizar `common/gw_loader.py`, `common/funnel.py`, `common/pdf_theme.py`
3. Agregar `src/report_<nuevo>.py` como entry point
4. Definir `outputs/<nuevo>/` en `config.py`
5. Documentar en `docs/`
