# Guía operativa

Ejecutar cada vez que se actualicen los insumos en `inputs/`. El flujo es on-demand, no hay procedimiento mensual aparte.

## 1. Actualizar insumos

Colocar **un solo** archivo de cada tipo vivo:

- `inputs/google_workspace/User_Download_*.xlsx`
- `inputs/rrhh/PERSONAL ACTIVO.xlsx` (fuente de puesto y adscripción)
- `inputs/rrhh/ESTRUCTURA.xlsx` (solo reportes `estructura_*`; plantilla deprecada)
- `inputs/organigrama/FGE_Correos_Organigrama_Consolidado_v5.xlsx`

Opcional: `inputs/rrhh/referencia/personal_referencia.xlsx` (rutas y campos del corte anterior). `UsuariosActivos RH.xlsx` va en `inputs/rrhh/archivo/`; el detector no lo lee.

Próximo pedido a RRHH: [solicitud-rrhh-personal-activo.md](solicitud-rrhh-personal-activo.md).

## 2. Validar

```bash
fiscalia-reporte validar
```

## 3. Generar reportes

```bash
fiscalia-reporte run
```

Solo algunos IDs:

```bash
fiscalia-reporte run --solo triada_cruce,estructura_pendientes
```

Catálogo (encendidos/apagados):

```bash
fiscalia-reporte listar
```

Salidas en `outputs/` según [insumos-y-salidas.md](insumos-y-salidas.md).

Limpiar entregables anteriores:

```bash
fiscalia-limpiar-outputs
```

## 4. Habilitar / deshabilitar reportes

Editar `enabled: true/false` en [`config/reportes.yaml`](../config/reportes.yaml).

Ejemplos frecuentes:

| Qué | IDs en el YAML |
|-----|----------------|
| Inventario GW (1:1 User Download) | `inventario_gw` |
| Duplicados | `estructura_duplicados_area`, `estructura_duplicados_persona`, `estructura_area_y_nominal` |
| CSV carga masiva | `estructura_carga_masiva`, `organigrama_carga_masiva` |
| PDFs ejecutivos | `triada_pdf`, `organigrama_pdf` |
| Auditoría catálogo v5 | `errores_estructura` (default `false`) |
| Debug universo | `unidades_efectivas_debug` (o `debug: true` en el YAML) |

Para excluir personal triada en duplicados por persona: regla compartida `excluir_triada` (ya referenciada en ese reporte).

## 5. Revisión manual

| Tarea | Archivo |
|-------|---------|
| Crear correos de área (ESTRUCTURA) | `outputs/estructura/correos_area_pendientes.xlsx` → hoja Pendientes |
| Crear correos (organigrama) | `outputs/organigrama/sin_correo_area.xlsx` |
| Cruces dudosos triada | `outputs/triada/cruce_dudoso.xlsx` |
| Políticas | `outputs/politicas/infractores_politicas.xlsx` |
| CSV Google Admin | `carga_masiva_gw_*.csv` o `correccion_masiva_gw_*.csv` |
| Inventario GW (filtrar / corregir display name / recortar licencias) | `outputs/google_workspace/inventario_correos.xlsx` |
| Clasificación área vs nominal (por unidad) | `outputs/organigrama/correos_clasificados.xlsx` → hoja Dudosos |

## Parámetros globales

En `config/reportes.yaml` → sección `global`:

| Parámetro | Default | Descripción |
|-----------|---------|-------------|
| `organigrama_nivel` | `UI` | Universo organigrama: `UR`, `UE`, `UI`, `UF` |
| `solo_activos` | `true` | Filtrar personal activo en RRHH |

Dominio FGE (triada, clasificación, umbrales): `config/dominio/*.json`. Ver [dominio.md](dominio.md).
