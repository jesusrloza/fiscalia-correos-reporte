# Mapa de salidas

Inventario de entregables generados por el repositorio.

## Triada (`outputs/triada/`)

| Archivo | Hojas | Audiencia | Acción operativa |
|---------|-------|-----------|------------------|
| `reporte_triada_YYYYMMDD.pdf` | — | Directivos | Solo lectura ejecutiva |
| `reporte_analisis_triada.xlsx` | Resumen, embudo | Dirección | Solo lectura ejecutiva |
| `cruce_bases_triada.xlsx` | Cruce | TI / RRHH | Revisión nominal, seguimiento adopción |
| `matching_dudoso.xlsx` | Dudosos | Operación | Revisión manual de matches |

## Organigrama (`outputs/organigrama/`)

| Archivo | Hojas | Audiencia | Acción operativa |
|---------|-------|-----------|------------------|
| `reporte_organigrama_YYYYMMDD.pdf` | — | Directivos | Solo lectura ejecutiva |
| `reporte_analisis_organigrama.xlsx` | Resumen | Dirección | Solo lectura ejecutiva |
| `sin_correo_area.xlsx` | Sin Correo de Área | **Operación** | **Crear cuenta / corregir OU** |
| `correo_area_sin_acceso.xlsx` | Sin acceso | Operación | Activar / capacitar uso |
| `cruce_organigrama.xlsx` | Cruce Completo | TI | Detalle técnico |
| `correos_clasificados.xlsx` | PorUnidad, PorCorreo, Dudosos | TI | Validar clasificación área vs nominal |

## Estructura RRHH (`outputs/estructura/`)

| Archivo | Hojas | Audiencia | Acción operativa |
|---------|-------|-----------|------------------|
| `correos_area_pendientes.xlsx` | Pendientes, Sin propuesta, Resumen, Config | **Operación** | **Crear cuentas faltantes** |
| `cruce_estructura_gw.xlsx` | Cruce | TI | Detalle técnico completo |
| `carga_masiva_gw_YYYYMMDD.csv` | — | TI | Subir a Google Admin (creación) |
| `correccion_masiva_gw_YYYYMMDD.csv` | — | TI | Subir a Google Admin (corrección OU/dept) |
| `duplicados/*.xlsx` | — | Optimización | Revisar cuentas redundantes (`--duplicados`) |

## Políticas (`outputs/politicas/`)

| Archivo | Hojas | Audiencia | Acción operativa |
|---------|-------|-----------|------------------|
| `infractores_politicas.xlsx` | Infractores, Resumen, Config | Dirección / TI | Atender incumplimientos |

## Intermedios (`outputs/intermedios/organigrama/`)

| Archivo | Consumido por |
|---------|---------------|
| `estructura_fge.json` | `generar_consolidado_organigrama` |
| `FGE_Correos_Organigrama_Consolidado_v4.xlsx` | `reporte_organigrama` |
| `unidades_efectivas.csv` | Debug (`--debug` en organigrama) |

## Guía rápida: ¿qué Excel abrir?

| Tarea | Archivo |
|-------|---------|
| Crear correos de área faltantes (plantilla RRHH) | `correos_area_pendientes.xlsx` → hoja Pendientes |
| Crear correos faltantes (organigrama) | `sin_correo_area.xlsx` |
| Revisar matches dudosos triada | `matching_dudoso.xlsx` |
| Ver incumplimientos de políticas | `infractores_politicas.xlsx` |
| CSV para Google Admin | `carga_masiva_gw_*.csv` o `correccion_masiva_gw_*.csv` |
