# Arquitectura

Una sola ejecución (`fiscalia-reporte run`) produce las salidas habilitadas en [`config/reportes.yaml`](../config/reportes.yaml). Los colegas instalan, colocan insumos y ejecutan; los desarrolladores configuran reportes y reglas.

Inventario de archivos: [insumos-y-salidas.md](insumos-y-salidas.md). Reglas de negocio: [dominio.md](dominio.md).

## Árbol

```
fiscalia-correos-reporte/
├── config.py                      # Rutas y constantes (carga config/dominio/)
├── config/
│   ├── reportes.yaml              # Catálogo: enabled, requires, reglas, outputs
│   ├── dominio/                   # triada, clasificación, umbrales
│   ├── puestos_estructura.json
│   ├── politicas_correo.json
│   ├── adscripciones_map.json
│   └── schemas/reportes.schema.json
├── inputs/
├── outputs/
├── docs/
├── tests/                         # pytest en la raíz del repo
├── pyproject.toml
└── src/
    ├── fge_reporte/
    │   ├── cli.py                 # fiscalia-reporte
    │   ├── core/                  # orquestador, data layer, identidad, reglas
    │   ├── reports/               # handlers y registry por ID
    │   ├── common/
    │   ├── inventario/            # universo User Download
    │   ├── triada/
    │   ├── organigrama/
    │   ├── estructura/
    │   └── politicas/
    └── limpiar_outputs.py         # fiscalia-limpiar-outputs
```

## CLI

| Comando | Rol |
|---------|-----|
| `fiscalia-reporte run` | Genera reportes habilitados (opcional `--solo id1,id2`) |
| `fiscalia-reporte validar` | Valida config e insumos sin generar |
| `fiscalia-reporte listar` | Catálogo de reportes |
| `fiscalia-limpiar-outputs` | Limpia `outputs/` |

## Cómo corre un reporte

1. [`cli.py`](../src/fge_reporte/cli.py) llama a `validar` / `ejecutar` / `listar`.
2. [`orchestrator.py`](../src/fge_reporte/core/orchestrator.py) carga el YAML, resuelve dependencias (`requires`) y ejecuta en orden.
3. [`data_context.py`](../src/fge_reporte/core/data_context.py) carga insumos una vez y cachea artefactos (p. ej. DataFrames de cruce).
4. [`reports/handlers.py`](../src/fge_reporte/reports/handlers.py) mapea cada ID al pipeline de `triada/`, `organigrama/`, `estructura/` o `politicas/`.

## Configuración

| Archivo | Propósito |
|---------|-----------|
| [`config/reportes.yaml`](../config/reportes.yaml) | Catálogo (`enabled`, `requires`, `outputs`, reglas) |
| [`config/schemas/reportes.schema.json`](../config/schemas/reportes.schema.json) | Validación del YAML |
| [`config/dominio/`](../config/dominio/) | Triada, clasificación de correos, umbrales |
| [`config/puestos_estructura.json`](../config/puestos_estructura.json) | Puestos en reporte estructura |
| [`config/politicas_correo.json`](../config/politicas_correo.json) | Reglas de políticas |
| [`config/adscripciones_map.json`](../config/adscripciones_map.json) | Histórico; rutas por CURP en `rrhh/referencia/` |

Reglas en el YAML: `all` (AND), `any` (OR), operadores `eq`, `gt`, `in`, etc. Lógica compleja (duplicados, mixto área/nominal) va a evaluadores nombrados en [`core/rules/evaluators.py`](../src/fge_reporte/core/rules/evaluators.py).

No duplicar el listado de IDs aquí: el YAML es la fuente de verdad.

## Convenciones

- Lógica de dominio en módulos por área: `triada/`, `organigrama/`, `estructura/`, `politicas/`
- Orquestación en `core/` y `reports/`
- `inputs/{google_workspace,rrhh,organigrama}/` — solo datos externos
- `outputs/` — entregables generados
- `docs/` — documentación versionada
- `.docs/` — notas locales (gitignored)

Salidas con fecha: `reporte_{dominio}_YYYYMMDD.pdf`, `carga_masiva_gw_YYYYMMDD.csv`, `correccion_masiva_gw_YYYYMMDD.csv`.

## Idioma

| Ámbito | Idioma |
|--------|--------|
| Nombres de archivo de salida | Español (`cruce_*`, no `crosswalk_*`) |
| Hojas y columnas Excel | Español |
| Valores enum en Excel | `exacto`, `aproximado`, `sin_cruce`, `Sí` / `No` |
| Mensajes CLI y errores | Español |
| Código Python interno | Inglés aceptable |

Mapa de columnas: [`src/fge_reporte/core/i18n_columnas.py`](../src/fge_reporte/core/i18n_columnas.py).
