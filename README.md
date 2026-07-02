# Fiscalía Correos Reporte

Sistema de reporteo automatizado para análisis de adopción de correos electrónicos institucionales de la **Fiscalía General del Estado de Michoacán (FGE)**.

Incluye dos reportes independientes:

| Reporte | Comando | Ámbito |
|---------|---------|--------|
| **Triada** | `python src/report_triada.py` | Personal operativo AMP, PDI y SP |
| **Organigrama** | `python src/report_organigrama.py` | Unidades del organigrama y correos de área |

Documentación detallada en [`docs/`](docs/README.md).

---

## Instalación

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate   # Linux/Mac
pip install -e .
```

---

## Archivos de entrada (`inputs/`)

| Reporte | Archivos |
|---------|----------|
| Triada | `rrhh.xlsx` + User Download (CSV o Excel) |
| Organigrama | `FGE_Correos_Consolidado_v3.xlsx` + User Download |
| Ambos | User Download de Google Admin |

Los nombres pueden configurarse en `config.py` (`RRHH_FILE`, `USER_DOWNLOAD_FILE`, `ORGANIGRAMA_FILE`).

---

## Uso

```bash
# Reporte triada (personal investigador)
python src/report_triada.py

# Reporte organigrama (estructura y correos de área)
python src/report_organigrama.py

# Modos parciales organigrama
python src/report_organigrama.py --solo-carga
python src/report_organigrama.py --solo-clasificacion
python src/report_organigrama.py --sin-pdf

# Limpiar salidas
python src/clean_output.py

# Datos de prueba (solo triada)
python src/generar_datos_ejemplo.py
```

También vía entry points: `fiscalia-reporte-triada`, `fiscalia-reporte-organigrama`, `fiscalia-clean-output`.

---

## Archivos de salida

### `outputs/triada/`

| Archivo | Audiencia |
|---------|-----------|
| `reporte_triada_YYYYMMDD.pdf` | Directivos |
| `reporte_analisis_triada.xlsx` | Dirección |
| `cruce_bases_triada.xlsx` | TI / RRHH / operación |
| `matching_dudoso.xlsx` | Revisión manual |

### `outputs/organigrama/`

| Archivo | Audiencia |
|---------|-----------|
| `reporte_organigrama_YYYYMMDD.pdf` | Directivos |
| `correos_clasificados.xlsx` | Validación TI |
| `cruce_organigrama.xlsx` | Operación |
| `reporte_analisis_organigrama.xlsx` | Dirección |
| `sin_correo_area.xlsx` | Seguimiento brechas |
| `correo_area_sin_acceso.xlsx` | Activación de cuentas |

---

## Estructura del proyecto

```
src/
├── report_triada.py          # Ejecutar: reporte triada
├── report_organigrama.py     # Ejecutar: reporte organigrama
├── clean_output.py
├── generar_datos_ejemplo.py
└── fge_reporte/              # Módulos internos
    ├── common/               # GW, embudo, tema PDF
    ├── triada/
    └── organigrama/
```

Ver [`docs/estructura-proyecto.md`](docs/estructura-proyecto.md).

---

## Configuración (`config.py`)

Parámetros principales:

- `PERIODOS_ACCESO` – ventanas temporales de último acceso
- `PATRONES_TRIADA`, `EXCLUSIONES_PUESTO` – filtro de personal
- `PALABRAS_CLAVE_CORREO_AREA` – clasificación de correos de área
- `ORGANIGRAMA_HEADER_ROW` – fila de encabezados del consolidado

---

## Licencia

Uso interno – Fiscalía General del Estado de Michoacán.
