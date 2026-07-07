# Runbook mensual — Correos FGE

## 1. Actualizar insumos

Colocar archivos en:

- `inputs/google_workspace/User_Download_*.xlsx`
- `inputs/rrhh/UsuariosActivos RH.xlsx`
- `inputs/rrhh/ESTRUCTURA.xlsx`
- `inputs/organigrama/FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx`

(Los archivos en `inputs/` raíz ya no se usan; coloque insumos solo en las carpetas semánticas.)

## 2. Regenerar consolidado

```bash
python src/generar_consolidado_organigrama.py
```

Salida: `outputs/intermedios/organigrama/FGE_Correos_Organigrama_Consolidado_v4.xlsx`

## 3. Reportes ejecutivos

```bash
python src/reporte_triada.py
python src/reporte_organigrama.py
python src/reporte_estructura.py
python src/reporte_politicas.py
```

## 4. Acciones operativas

```bash
# Crear cuentas pendientes (estructura RRHH)
python src/generar_carga_masiva_gw.py --origen estructura

# Crear cuentas desde organigrama (sin_correo_area con propuesta V2)
python src/generar_carga_masiva_gw.py --origen organigrama

# Corregir OU/Department
python src/generar_correccion_masiva_gw.py --origen organigrama
python src/generar_correccion_masiva_gw.py --origen gw_generico
```

## 5. Revisión manual

| Archivo | Acción |
|---------|--------|
| `outputs/organigrama/sin_correo_area.xlsx` | Crear / corregir OU |
| `outputs/estructura/correos_area_pendientes.xlsx` | Crear cuentas área |
| `outputs/politicas/infractores_politicas.xlsx` | Atender incumplimientos |
| `outputs/triada/matching_dudoso.xlsx` | Validar matches |

## Parámetros de universo (`config.py`)

| Parámetro | Default | Descripción |
|-----------|---------|-------------|
| `ORGANIGRAMA_NIVEL` | `UI` | Universo organigrama: UR, UE, UI, UF |
| `PATRONES_TRIADA` | MP, PDI, Perito | Identificación triada |
| `puestos_estructura.json` | — | Puestos incluidos en reporte estructura |
| `politicas_correo.json` | — | Reglas de cumplimiento |

## Criterios de aceptación

- PDFs triada y organigrama generados sin error
- KPIs en PDF coinciden con hoja Resumen de `reporte_analisis_*.xlsx`
- Consolidado v4 en `outputs/intermedios/`, no en `inputs/`
- CSV GW listos para subir cuando hay pendientes

## Limpieza entre ciclos (opcional)

```bash
python src/limpiar_outputs.py
```

## Comandos deprecados

Ver [convenciones-repo.md](convenciones-repo.md).
