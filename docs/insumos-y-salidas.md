# Insumos y salidas

Fuente de verdad de IDs, `enabled` y rutas: [`config/reportes.yaml`](../config/reportes.yaml).

## Insumos (`inputs/`)

```
inputs/
  google_workspace/   User_Download_*.xlsx (un solo archivo)
  rrhh/               PERSONAL ACTIVO.xlsx, ESTRUCTURA.xlsx
  organigrama/        FGE_Correos_Organigrama_Consolidado_v5.xlsx
```

Dejar **un solo** User Download en `google_workspace/` (la auto-detección elige por nombre alfabético). `PERSONAL ACTIVO.xlsx` se prefiere sobre `UsuariosActivos RH.xlsx`.

El catálogo v5 se descarga de Drive y se sustituye cuando el equipo lo actualice. No se regenera en `outputs/`.

### User_Download_*.xlsx

| Campo | Valor |
|-------|-------|
| **Origen** | Exportación Google Admin (Workspace) |
| **Fuente de verdad para** | Cuentas que existen en GW |
| **Columnas clave** | Email Address, First/Last Name, Org Unit Path, Department, Last Sign In, Status, CURP (cuando esté disponible) |

Lo usan todos los reportes con `requires: google_workspace`.

### PERSONAL ACTIVO.xlsx

| Campo | Valor |
|-------|-------|
| **Origen** | RRHH FGE — personal activo |
| **Columnas clave** | Puesto, CURP, Estatus, Adscripción (notación corta o breadcrumb) |

Reportes: `triada_*`, `politicas_infractores`. Adscripciones cortas → ruta larga: [`config/adscripciones_map.json`](../config/adscripciones_map.json).

### ESTRUCTURA.xlsx

| Campo | Valor |
|-------|-------|
| **Origen** | RRHH — titulares en cargos de estructura |

Reportes: `estructura_*`, `politicas_infractores`, enriquecimiento de `organigrama_sin_correo_area`. Puestos: [`config/puestos_estructura.json`](../config/puestos_estructura.json).

### FGE_Correos_Organigrama_Consolidado_v5.xlsx

| Campo | Valor |
|-------|-------|
| **Origen** | Catálogo compartido en Drive (correos de área del organigrama) |
| **Fuente de verdad para** | Unidades UR/UE/UI/UF, correos verificados en Google y propuestas |
| **Columnas clave** | ID, unidades, titular, Nivel Renglón, Correos Verificados en Google, Propuestas, Origen |

Reportes: `organigrama_*`, `estructura_cruce`, `errores_estructura`. El cruce vivo con GW usa el User Download; las propuestas alimentan pendientes y `sin_correo_area`.

---

## Salidas (`outputs/`)

### Triada (`outputs/triada/`)

Cruza personal operativo AMP / PDI / Perito (RRHH) con **cuentas nominales** de Google Workspace (una persona = un voto; varios nominales se unen con OR). Universo = RH activo; “con acceso” = algún ingreso registrado, no Active vs Suspended.

| Archivo | Audiencia | Uso |
|---------|-----------|-----|
| `reporte_triada_YYYYMMDD.pdf` | Directivos | Lectura ejecutiva (Universo / Correos creados / Con acceso) |
| `reporte_analisis_triada.xlsx` | Dirección | Resumen y embudo |
| `cruce_bases_triada.xlsx` | TI / RRHH | Cruce nominal, adopción, método de cruce |
| `cruce_dudoso.xlsx` | Operación | Revisión manual de matches |

Patrones de puesto: [`config/dominio/triada.json`](../config/dominio/triada.json). Identidad y KPIs: [dominio.md](dominio.md#triada-personas-rh--correo-nominal).

### Inventario GW (`outputs/google_workspace/`)

Universo: cada renglón del User Download. Clasificación área vs nominal; RRHH es opcional.

| Archivo | Audiencia | Uso |
|---------|-----------|-----|
| `inventario_correos.xlsx` | TI / Dirección | Inventario (1:1); AreaNombrePersona; Dudosos; NominalEnCatalogoV5; PersonaVariosCorreos; Resumen |

Filtrar Inventario por Puesto (p. ej. auxiliar administrativo) o por área con nombre de persona. Detalle de reglas: [dominio.md](dominio.md#inventario-gw-universo-user-download).

### Organigrama (`outputs/organigrama/`)

Unidades del organigrama con correo de área, verificado en GW. El universo lo define `organigrama_nivel` (`UR` / `UE` / `UI` / `UF`). El catálogo v5 en `inputs/organigrama/` es el insumo directo.

| Archivo | Audiencia | Uso |
|---------|-----------|-----|
| `reporte_organigrama_YYYYMMDD.pdf` | Directivos | Lectura ejecutiva |
| `reporte_analisis_organigrama.xlsx` | Dirección | Métricas por nivel |
| `sin_correo_area.xlsx` | **Operación** | Crear cuenta / corregir OU |
| `correo_area_sin_acceso.xlsx` | Operación | Activar / capacitar uso |
| `cruce_organigrama.xlsx` | TI | Cruce técnico completo |
| `correos_clasificados.xlsx` | TI | Área vs nominal (hojas PorUnidad, PorCorreo, Dudosos) |
| `carga_masiva_gw_YYYYMMDD.csv` | TI | Crear cuentas en Google Admin |
| `correccion_masiva_gw_YYYYMMDD.csv` | TI | Corregir OU/Department |

Clasificación: [dominio.md](dominio.md#clasificación-área-vs-nominal).

### Estructura RRHH (`outputs/estructura/`)

Plantilla `ESTRUCTURA.xlsx` cruzada con el catálogo v5 y GW. Columnas de cruce en español: `Estado del cruce`, `Similitud del cruce`.

| Archivo | Audiencia | Uso |
|---------|-----------|-----|
| `correos_area_pendientes.xlsx` | **Operación** | Crear cuentas (hojas Pendientes, Sin propuesta, Resumen, Config) |
| `cruce_estructura_gw.xlsx` | TI | Cruce técnico completo |
| `carga_masiva_gw_YYYYMMDD.csv` | TI | Crear cuentas en Google Admin |
| `duplicados/duplicados_por_area.xlsx` | Optimización | Más de un correo de área por unidad |
| `duplicados/duplicados_por_persona.xlsx` | Optimización | Más de un nominal (excluye triada si aplica `excluir_triada`) |
| `duplicados/estructura_area_y_nominal.xlsx` | Optimización | Titulares con área y nominal a la vez |

`correccion_masiva_generica` (CSV de OU genérica) está **deshabilitado**; si se enciende, escribe `outputs/estructura/correccion_masiva_gw_YYYYMMDD.csv`.

### Políticas (`outputs/politicas/`)

Reglas en [`config/politicas_correo.json`](../config/politicas_correo.json).

| Archivo | Hojas | Uso |
|---------|-------|-----|
| `infractores_politicas.xlsx` | Infractores, Resumen, Config | Priorizar por severidad; filtrar Infractores por regla |

### Intermedios (`outputs/intermedios/organigrama/`)

Ya no se genera consolidado v4/v5. Solo debug si se habilita `unidades_efectivas_debug`:

| Archivo | Consumido por |
|---------|---------------|
| `unidades_efectivas.csv` | debug (`unidades_efectivas_debug` o `debug: true`) |

### Diagnóstico (`outputs/organigrama/errores/`)

`errores_estructura` (default `enabled: false`): `errores_estructura_YYYYMMDD.json`. Ver [dominio.md](dominio.md#auditoría-del-catálogo-v5).

---

## ¿Qué Excel abrir?

| Tarea | Archivo |
|-------|---------|
| Crear correos de área faltantes (plantilla RRHH) | `correos_area_pendientes.xlsx` → Pendientes |
| Crear correos faltantes (organigrama) | `sin_correo_area.xlsx` |
| Revisar matches dudosos triada | `cruce_dudoso.xlsx` |
| Incumplimientos de políticas | `infractores_politicas.xlsx` |
| CSV para Google Admin | `carga_masiva_gw_*.csv` o `correccion_masiva_gw_*.csv` |
| Inventario GW 1:1 (filtrar, corregir nombres, recortar licencias) | `inventario_correos.xlsx` |
