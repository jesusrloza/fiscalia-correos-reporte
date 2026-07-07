# Reporte de Políticas de Correo

## Descripción

Evalúa incumplimientos de políticas vigentes de uso de correo institucional. El Excel resultante está categorizado por regla y severidad, listo para servir como base de comunicación hacia usuarios y reducir el consumo de cuentas.

## Comando

```bash
python src/reporte_politicas.py
```

Entry point: `fiscalia-reporte-politicas`.

## Configuración

Archivo: [`config/politicas_correo.json`](../config/politicas_correo.json)

Cada regla tiene:

| Campo | Descripción |
|-------|-------------|
| `id` | Identificador único |
| `descripcion` | Texto para el reporte y comunicación |
| `activa` | Si se evalúa en el ciclo |
| `severidad` | `alta` o `media` |
| Parámetros opcionales | p. ej. `categorias_excluidas`, `puestos` |

### Reglas activas (inicial)

1. **prof_especializado_con_correo** — Profesional especializado (categoría 3) no debe tener correo nominal en GW
2. **max_un_correo_nominal** — Una persona no puede tener más de un correo nominal
3. **max_un_correo_area_por_unidad** — Una unidad no debe tener más de un correo de área
4. **titular_requiere_area_y_nominal** — Titular de puesto configurado debe tener par área + nominal

## Insumos

| Archivo | Uso |
|---------|-----|
| User Download | Cuentas reales en GW |
| UsuariosActivos RH | Categoría, CURP, puesto |
| ESTRUCTURA.xlsx | Titulares y unidades |
| V2 Estructura | Crosswalk y duplicados por área |
| Consolidado v4 | Contexto organigrama (vía duplicados) |

Ver [catalogo-insumos.md](catalogo-insumos.md).

## Salida (`outputs/politicas/`)

| Hoja | Contenido |
|------|-----------|
| **Infractores** | Una fila por infracción: regla, severidad, persona/unidad, correo(s), evidencia |
| **Resumen por regla** | Conteos agrupados por regla y severidad |
| **Config activa** | Snapshot de reglas vigentes en el ciclo |

## Uso operativo

1. Ejecutar tras actualizar insumos y reportes base (ver [runbook-mensual.md](runbook-mensual.md)).
2. Revisar hoja **Resumen por regla** para priorizar por severidad.
3. Filtrar hoja **Infractores** por regla para preparar comunicaciones segmentadas.
4. Atender incumplimientos: desactivar cuenta, corregir OU, o solicitar excepción documentada.

## Relación con otros reportes

- **Duplicados** (`reporte_estructura --duplicados`): lógica compartida para reglas de área y nominal
- **Triada**: regla de profesional especializado cruza categoría RRHH con clasificación GW
- **Organigrama/Estructura**: titulares sin par área+nominal
