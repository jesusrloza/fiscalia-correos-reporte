# Fiscalía Correos Reporte

Sistema de reporteo automatizado para análisis de adopción de correos electrónicos institucionales de la **Fiscalía General del Estado de Michoacán (FGE)**.

| Reporte | Comando | Ámbito |
|---------|---------|--------|
| **Triada** | `python src/reporte_triada.py` | Personal operativo AMP, PDI y SP |
| **Organigrama** | `python src/reporte_organigrama.py` | Unidades del organigrama y correos de área |
| **Estructura RRHH** | `python src/reporte_estructura.py` | Plantilla ESTRUCTURA y correos de área pendientes |
| **Políticas** | `python src/reporte_politicas.py` | Infractores de políticas de uso de correo |

Documentación detallada en [`docs/`](docs/README.md). Notas de ejecución del plan en [`.docs/PLAN-MAESTRO.md`](.docs/PLAN-MAESTRO.md) (local, no versionado).

---

## Instalación

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .
```

---

## Insumos (`inputs/`)

| Carpeta | Archivos |
|---------|----------|
| `google_workspace/` | `User_Download_*.xlsx` |
| `rrhh/` | `UsuariosActivos RH.xlsx`, `ESTRUCTURA.xlsx` |
| `organigrama/` | `FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx` |

Los archivos en `inputs/` (raíz) siguen detectándose durante la transición. **No generar** artefactos en `inputs/` — el consolidado v4 va a `outputs/intermedios/organigrama/`.

Ver [docs/catalogo-insumos.md](docs/catalogo-insumos.md).

---

## Uso

```bash
# Consolidado organigrama v4
python src/generar_consolidado_organigrama.py

# Reportes
python src/reporte_triada.py
python src/reporte_organigrama.py
python src/reporte_estructura.py
python src/reporte_politicas.py

# Acciones masivas Google Admin
python src/generar_carga_masiva_gw.py --origen estructura
python src/generar_carga_masiva_gw.py --origen organigrama
python src/generar_correccion_masiva_gw.py

# Limpieza
python src/limpiar_outputs.py
```

Modos organigrama: `--solo-carga`, `--solo-clasificacion`, `--sin-pdf`, `--nivel UF`, `--debug`.

---

## Salidas (`outputs/`)

| Carpeta | Contenido principal |
|---------|---------------------|
| `triada/` | PDF, cruce, matching dudoso |
| `organigrama/` | PDF, sin_correo_area, correo_area_sin_acceso |
| `estructura/` | correos_area_pendientes, carga_masiva CSV |
| `politicas/` | infractores_politicas.xlsx |
| `intermedios/organigrama/` | consolidado v4, JSON, debug CSV |

---

## Configuración

- `config.py` — parámetros globales y rutas
- `config/puestos_estructura.json` — puestos incluidos en reporte estructura
- `config/politicas_correo.json` — reglas de cumplimiento de correo

---

## Convención de scripts

Scripts operativos en `src/`:

- `reporte_*.py` — pipelines de reporte y diagnóstico
- `generar_*.py` — generadores de artefactos (consolidado, carga/corrección GW)
- `limpiar_*.py` — utilidades de mantenimiento

Datos sintéticos para pruebas locales: `python tests/fixtures/generar_datos_ejemplo.py`

---

## Licencia

Uso interno – Fiscalía General del Estado de Michoacán.
