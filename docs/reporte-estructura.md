# Reporte de Estructura RRHH y Correos de Área

## Descripción

Evalúa qué unidades de la plantilla **ESTRUCTURA.xlsx** (RRHH) requieren creación de **correo institucional de área**, usando:

- `inputs/rrhh/ESTRUCTURA.xlsx` — fuente de verdad de puestos y titulares
- `inputs/organigrama/FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx` — propuesta de correos (crosswalk)
- User Download de Google Admin — verificación de existencia

## Comandos

```bash
# Reporte principal de faltantes
python src/reporte_estructura.py

# Solo validar carga
python src/reporte_estructura.py --solo-carga

# Incluir reportes de duplicidad (Fase 2)
python src/reporte_estructura.py --duplicados

# Excluir cuentas de triada en análisis de duplicados (Fase 3)
python src/reporte_estructura.py --duplicados --excluir-triada

# CSV para carga masiva en Google Admin
python src/generar_carga_masiva_gw.py
python src/generar_carga_masiva_gw.py --password-aleatoria
```

Entry points: `fiscalia-reporte-estructura`, `fiscalia-generar-carga-masiva-gw`.

## Configuración de puestos

Archivo: [`config/puestos_estructura.json`](../config/puestos_estructura.json)

Cada entrada define una **familia de puesto** con `incluir: true|false`:

```json
{ "puesto": "FISCAL ESPECIALIZADO", "incluir": true }
```

Una sola entrada cubre las variantes **A**, **B** y **C** (p. ej. `FISCAL ESPECIALIZADO A/B/C`). También aplica a `DIRECTOR GENERAL`, `DIRECTOR GENERAL A` y `DIRECTOR GENERAL B`.

Reglas de resolución:

1. El texto del Excel se normaliza (p. ej. `DIRECTOR ÁREA "A"` → `DIRECTOR DE ÁREA A`).
2. Se deriva la familia quitando sufijo ` A`, ` B` o ` C` al final.
3. Se busca la entrada del config por coincidencia exacta o por familia; **la entrada más larga gana** (así `SUBDIRECTOR ESPECIALIZADO` no cae bajo `SUBDIRECTOR`).
4. Sin match en config → el puesto se excluye del reporte.

La categoría numérica de RRHH no va en el JSON; sigue en cada fila de `ESTRUCTURA.xlsx` para el detalle del reporte.

## Salidas (`outputs/estructura/`)

| Archivo | Contenido |
|---------|-----------|
| `correos_area_pendientes.xlsx` | Pendientes, sin propuesta, cubiertos, resumen |
| `cruce_estructura_gw.xlsx` | Detalle operativo completo |
| `carga_masiva_gw_YYYYMMDD.csv` | Plantilla Google Admin (desde generador) |
| `duplicados/` | Reportes Fase 2 (con `--duplicados`) |

## Estados por unidad

| Estado | Significado |
|--------|-------------|
| `pendiente_crear` | Propuesta V2 válida (área), no existe en GW |
| `sin_propuesta` | Sin match en V2; revisión manual |
| `cubierto` | Correo de área propuesto o detectado en GW |
| `propuesta_nominal` | V2 propone correo nominal, no de área |

## Ciclo operativo

1. Sobrescribir insumos en `inputs/{rrhh,google_workspace,organigrama}/` cuando haya actualizaciones.
2. Ajustar `config/puestos_estructura.json` si se excluyen puestos del alcance.
3. Ejecutar `reporte_estructura.py`.
4. Revisar hoja **Sin propuesta** y completar correos manualmente si aplica.
5. Ejecutar `generar_carga_masiva_gw.py` para crear cuentas pendientes en Google Admin.

## Relación con otros reportes

- **Organigrama** (`reporte_organigrama.py`): análisis por renglón UR/UE/UI/UF del consolidado v4.
- **Triada** (`reporte_triada.py`): personal operativo MP/PDI/Perito.
- **Estructura**: plantilla RRHH de titulares y mandos medios; no reemplaza organigrama.

La optimización de cuentas de profesionales especializados (triada) es análisis posterior; use `--excluir-triada` en duplicados para omitirlos.
