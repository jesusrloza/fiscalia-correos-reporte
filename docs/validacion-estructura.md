# Validación de Estructura V2

Auditoría de calidad de datos del Excel de estructura FGE antes de generar el consolidado de organigrama.

## Comando

```bash
# Default: solo errores de calidad en el Excel (acentos, separadores, dominios, etc.)
python src/reporte_errores_estructura.py

# Con --google: lo anterior + correos/alias documentados que no existen en User Download
python src/reporte_errores_estructura.py --google
python src/reporte_errores_estructura.py --google path/al/User_Download.xlsx

python src/reporte_errores_estructura.py --estructura path.xlsx --salida path.json
```

También vía entry point: `fiscalia-reporte-errores-estructura`.

### Flags

| Flag | Descripción |
|------|-------------|
| `--estructura` | Excel de estructura FGE (default: auto-detectar en `inputs/`) |
| `--google` | Incluye `propuesta_sin_gw` y `recuperable_normalizacion` (correos/alias de estructura ausentes en User Download). Sin ruta: auto-detecta en `inputs/`. |
| `--salida` | Ruta del JSON (default: `outputs/organigrama/errores/errores_estructura_YYYYMMDD.json`) |

**Modo por defecto** (`google_provisto: false`): checklist para corregir el Excel (typos, acentos, separadores, duplicados, conteo).

**Modo `--google`** (`google_provisto: true`): además lista cada correo/alias válido en estructura que no aparece en Google Admin (propuestas o cuentas aún no creadas).

## Salida

JSON con metadatos y lista de hallazgos ordenados por fila Excel y columna.

Cada hallazgo incluye:

| Campo | Descripción |
|-------|-------------|
| `fila_excel` | Número de fila en el Excel (1-based) |
| `columna` | Nombre lógico (`correo`, `alias`, etc.) |
| `columna_num` | Índice de columna |
| `codigo` | Tipo de error (ver catálogo) |
| `severidad` | `error`, `warning` o `info` |
| `mensaje` | Descripción legible |
| `valor_actual` | Valor detectado en la celda |
| `valor_sugerido` | Corrección recomendada (si aplica) |
| `unidad_*` | Contexto de jerarquía orgánica |

## Catálogo de códigos

| Código | Severidad | Descripción |
|--------|-----------|-------------|
| `dominio_typo` | error | Typo de dominio (p. ej. `.go.mx` → `.gob.mx`) |
| `dominio_no_institucional` | error | Dominio fuera de los institucionales válidos |
| `correo_malformado` | error | Texto con `@` que no parsea como correo |
| `caracter_invalido_correo` | error | Acentos u otros caracteres no ASCII en la parte local (p. ej. `secretaríaparticular@…`) |
| `separador_faltante` | warning | Varios correos sin coma, `;` o ` y ` |
| `correo_duplicado_columnas` | warning | Mismo correo en `correo` y `alias` |
| `correo_duplicado_global` | info | Mismo correo en renglones distintos |
| `propuesta_sin_gw` | info | Documentado en estructura pero no en User Download (**solo con `--google`**) |
| `recuperable_normalizacion` | warning | Verificable en GW solo tras corregir dominio (**solo con `--google`**) |
| `fila_resumen` | info | Fila de totales del Excel (`N UNIDADES RESPONSABLES` / `M UNIDADES EJECUTORAS`); se omite en el pipeline |
| `conteo_registros` | warning | Total de renglones útiles (sin fila de totales) ≠ 240 |

## Flujo operativo

1. Actualizar insumos en `inputs/{organigrama,google_workspace}/`.
2. Ejecutar `reporte_errores_estructura.py` y corregir errores de calidad (`error` / `warning`).
3. (Opcional) Ejecutar `reporte_errores_estructura.py --google` para revisar propuestas sin cuenta en GW.
4. Regenerar consolidado: `generar_consolidado_organigrama.py`.
5. Ejecutar reporte organigrama: `reporte_organigrama.py`.

Ver también [consolidado-organigrama.md](consolidado-organigrama.md).
