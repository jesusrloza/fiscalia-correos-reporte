# Fiscalía Correos Reporte

Sistema de reporteo automatizado para análisis de adopción de correos electrónicos institucionales de la **Fiscalía General del Estado de Michoacán (FGE)**.

Un solo comando genera todos los reportes habilitados en [`config/reportes.yaml`](config/reportes.yaml).

Documentación: [`docs/`](docs/README.md)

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
| `rrhh/` | `PERSONAL ACTIVO.xlsx`, `ESTRUCTURA.xlsx` (deprecada para personal); opcional `referencia/` |
| `organigrama/` | `FGE_Correos_Organigrama_Consolidado_v5.xlsx` |

Ver [docs/insumos-y-salidas.md](docs/insumos-y-salidas.md).

---

## Uso (colegas)

```bash
# 1. Validar que los insumos estén en su lugar
fiscalia-reporte validar

# 2. Generar todos los reportes habilitados
fiscalia-reporte run

# Ver catálogo de reportes (encendidos/apagados)
fiscalia-reporte listar

# Solo algunos reportes
fiscalia-reporte run --solo triada_cruce,estructura_pendientes

# Limpiar outputs/
fiscalia-limpiar-outputs
```

---

## Salidas (`outputs/`)

| Carpeta | Contenido principal |
|---------|---------------------|
| `triada/` | PDF, cruce, cruce_dudoso |
| `organigrama/` | PDF, sin_correo_area, correo_area_sin_acceso |
| `estructura/` | correos_area_pendientes, duplicados/, carga_masiva CSV |
| `politicas/` | infractores_politicas.xlsx |
| `intermedios/organigrama/` | debug (`unidades_efectivas.csv` si se habilita) |

Guía: [docs/insumos-y-salidas.md](docs/insumos-y-salidas.md) · [docs/guia-operativa.md](docs/guia-operativa.md)

---

## Configuración (desarrolladores)

| Archivo | Propósito |
|---------|-----------|
| [`config/reportes.yaml`](config/reportes.yaml) | Catálogo de reportes (`enabled`, `requires`, reglas) |
| [`config/dominio/`](config/dominio/) | Triada, clasificación correos, umbrales |
| [`config/puestos_estructura.json`](config/puestos_estructura.json) | Puestos en reporte estructura |
| [`config/politicas_correo.json`](config/politicas_correo.json) | Reglas de políticas |
| [`config/adscripciones_map.json`](config/adscripciones_map.json) | Histórico; las rutas van por CURP en `referencia/` |

---

## Licencia

Uso interno – Fiscalía General del Estado de Michoacán.
