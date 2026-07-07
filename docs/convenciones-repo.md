# Convenciones del repositorio

## Scripts ejecutables (`src/`)

| Prefijo | Rol | Ejemplos |
|---------|-----|----------|
| `reporte_` | Pipelines de reporte o diagnóstico | `reporte_triada.py`, `reporte_organigrama.py`, `reporte_estructura.py`, `reporte_politicas.py`, `reporte_errores_estructura.py` |
| `generar_` | Generadores de artefactos | `generar_consolidado_organigrama.py`, `generar_carga_masiva_gw.py`, `generar_correccion_masiva_gw.py` |
| `limpiar_` | Utilidades de mantenimiento | `limpiar_outputs.py` |

Reglas:
- Español en nombres de scripts (alineado con salidas `reporte_*.pdf` y CLI `fiscalia-reporte-*`).
- Snake_case en todo el repo.
- Módulos internos en `src/fge_reporte/` no llevan prefijo `reporte_`.

## Fixtures de prueba (`tests/fixtures/`)

| Script | Rol |
|--------|-----|
| `generar_datos_ejemplo.py` | RRHH y User Download sintéticos para pruebas locales |

Por defecto escribe en `tests/fixtures/sample_inputs/`. Use `--dest inputs` solo si desea poblar `inputs/` operativo.

## Entry points CLI (`pip install -e .`)

- `fiscalia-reporte-triada`
- `fiscalia-reporte-organigrama`
- `fiscalia-reporte-estructura`
- `fiscalia-reporte-politicas`
- `fiscalia-generar-consolidado-organigrama`
- `fiscalia-generar-carga-masiva-gw`
- `fiscalia-generar-correccion-masiva-gw`
- `fiscalia-limpiar-outputs`

## Carpetas

| Carpeta | Contenido |
|---------|-----------|
| `inputs/{google_workspace,rrhh,organigrama}/` | Solo datos externos |
| `outputs/intermedios/` | JSON, consolidado v4, debug |
| `outputs/{triada,organigrama,estructura,politicas}/` | Entregables |
| `docs/` | Documentación versionada en git |
| `.docs/` | Notas temporales de ejecución del plan (no versionado) |

## Salidas con fecha

- PDF: `reporte_{dominio}_YYYYMMDD.pdf`
- CSV GW: `carga_masiva_gw_YYYYMMDD.csv`, `correccion_masiva_gw_YYYYMMDD.csv`
