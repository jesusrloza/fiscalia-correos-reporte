# Consolidado de Correos de Organigrama (v4)

## Descripción

El consolidado v4 es el **insumo intermedio** para el reporte de organigrama. Contiene una fila por cada renglón de la estructura FGE, con correos verificados contra Google Admin y metadatos del titular.

A diferencia de la v3, **no omite unidades sin correo en Google**: todas las filas de estructura aparecen; la columna de correos queda vacía cuando no hay match.

## Ubicación de archivos

| Tipo | Carpeta | Ejemplos |
|------|---------|----------|
| **Raw** (sobrescribir) | `inputs/` | `User_Download_*.xlsx`, `UsuariosActivos RH.xlsx`, `FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx` |
| **Generados** | `inputs/generated/` | `estructura_fge.json`, `FGE_Correos_Organigrama_Consolidado_v4.xlsx` |

Los archivos en `inputs/` están en `.gitignore` por contener datos sensibles.

## Generación

```bash
python src/generar_consolidado_organigrama.py
```

### Flags

| Flag | Descripción |
|------|-------------|
| `--estructura` | Excel de estructura FGE (default: auto-detectar en `inputs/`) |
| `--google` | User Download de Google Admin (default: auto-detectar) |
| `--json` | Ruta del JSON intermedio (default: `inputs/generated/estructura_fge.json`) |
| `--salida` | Ruta del consolidado (default: `inputs/generated/FGE_Correos_Organigrama_Consolidado_v4.xlsx`) |
| `--solo-extraer-json` | Solo genera `estructura_fge.json` sin consolidado |

También vía entry point: `fiscalia-generar-consolidado-organigrama`.

## Columnas del consolidado v4

| Columna | Origen |
|---------|--------|
| Unidad Responsable / Ejecutora / Informante / Final | Estructura (forward-fill) |
| Nombre(s), Ap. Paterno, Ap. Materno | Estructura |
| Nivel Renglón | Profundidad del renglón (UR, UE, UI, UF) |
| Correos Verificados en Google | Todos los correos y alias del renglón en estructura V2 que existen en User Download (nominales y de área) |

No se exportan correo principal, alias, región ni estatus en el archivo final.

### Reglas de verificación

- Por cada uno de los **240 renglones** útiles, se toman las columnas `correo` y `alias` del Excel de estructura.
- La fila final de totales (`N UNIDADES RESPONSABLES` / `M UNIDADES EJECUTORAS`) se omite siempre; no entra al JSON ni al consolidado, aunque cambie el número de UR/UE.
- Se conservan **todos** los correos que aparecen en User Download (cuentas reales); los que no existen en GW se omiten (propuestas/planeadas).
- Los dominios se normalizan antes del cruce (p. ej. `@fiscaliamichoacan.go.mx` → `@fiscaliamichoacan.gob.mx`) para tolerar typos en la estructura.
- No se agregan cuentas de Google que no estén documentadas en el renglón correspondiente de la estructura.

## Validaciones en consola

Al generar, el script reporta:

- Total de registros (esperado: 240)
- Filas con/sin correo verificado en Google
- Correos únicos verificados vs. propuestas sin match en GW
- Correos recuperados por normalización de dominio
- Presencia de *Unidad de Extinción de Dominio*
- Ruta del archivo generado

## Ciclo operativo

1. Sobrescribir `User_Download` y/o Excel de estructura en `inputs/` cuando haya actualizaciones.
2. (Opcional) Auditar calidad del Excel: `python src/reporte_errores_estructura.py --google` — ver [validacion-estructura.md](validacion-estructura.md).
3. Ejecutar `generar_consolidado_organigrama.py`.
4. Ejecutar `report_organigrama.py` (lee automáticamente desde `inputs/generated/`).

## Migración desde v3

- El archivo `FGE_Correos_Consolidado_v3.xlsx` puede archivarse; ya no es el insumo principal.
- La v3 filtraba solo filas con correo en Google (~155); la v4 incluye las ~240 unidades.
- El reporte organigrama mantiene el mismo nivel por defecto (`UI`) para compatibilidad de análisis.

## Transición futura (Google Drive)

Cuando el consolidado se edite colaborativamente en Google Drive:

1. Descargar la versión actualizada.
2. Sobrescribir `inputs/generated/FGE_Correos_Organigrama_Consolidado_v4.xlsx`.
3. Ejecutar solo `report_organigrama.py` (sin regenerar desde estructura).
4. Archivar el Excel de estructura V2 y retirar el generador automático.
