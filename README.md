# 🏛️ Fiscalía Correos Reporte

**Sistema de reporteo automatizado para análisis de adopción de correos electrónicos institucionales**  
Fiscalía General del Estado de Michoacán (FGE)

---

## 📋 Descripción

Este sistema analiza la adopción de correos institucionales en **"la triada"**:
- **PDI**: Agentes de Policía de Investigación
- **Peritos**: Personal de Servicios Periciales
- **MPs**: Agentes del Ministerio Público

Cruza automáticamente los datos de Recursos Humanos con el directorio de Google Workspace
usando **fuzzy matching** (coincidencia aproximada de nombres) y genera reportes
detallados en Excel y PDF.

### Audiencia de los entregables

| Entregable | Audiencia | Contenido |
|------------|-----------|-----------|
| `reporte_triada.pdf` | Fiscal general y vicefiscales | Diagnóstico ejecutivo con KPIs, gráficos y conclusiones (sin datos personales) |
| `reporte_analisis_triada.xlsx` | Dirección y coordinaciones | Tablas consolidadas de cobertura, adopción y recencia de acceso |
| `cruce_bases_triada.xlsx` | TI, RRHH y operación | Detalle nominal para revisión manual, tablas dinámicas y seguimiento de casos |

### Embudo de análisis

```
Total empleados triada activos
  └─ Con correo institucional asignado
      └─ Han accedido al menos una vez
          └─ Última semana / mes / 6 meses / año / más de un año
```

---

## 🚀 Instalación

### Requisitos previos
- Python 3.9 o superior
- pip

### Pasos

```bash
# 1. Clonar o descargar el repositorio
git clone <url-del-repo>
cd fiscalia-correos-reporte

# 2. Crear entorno virtual
python -m venv .venv

# 3. Activar entorno virtual
# En Linux/Mac:
source .venv/bin/activate
# En Windows:
.venv\Scripts\activate

# 4. Instalar dependencias
pip install -e .
# O alternativamente:
pip install -r requirements.txt
```

---

## 📁 Archivos de entrada

Coloca los archivos en la carpeta `inputs/`:

| Archivo | Formato | Descripción |
|---------|---------|-------------|
| `rrhh.xlsx` | Excel | Listado de personal de RRHH con columnas: Nombre, CURP, Puesto, Estatus, etc. |
| `user_download.csv` | CSV | Exportación de Google Workspace con: First Name, Last Name, Email, Last Sign In |

### Notas sobre el archivo RRHH
- Las primeras 6 filas pueden contener logos y títulos (se omiten automáticamente)
- La fila 7 debe contener los encabezados de columna
- Si la estructura es diferente, ajusta `RRHH_HEADER_ROW` en `config.py`

### Notas sobre el User Download
- Se auto-detecta el primer archivo `.csv` en `inputs/`
- Si es Excel, se auto-detecta el segundo `.xlsx` (el primero se asume como RRHH)
- Puedes especificar nombres exactos en `config.py`

---

## ▶️ Uso

```bash
# Asegúrate de tener el entorno virtual activado
python src/main.py
```

El sistema:
1. Carga y valida ambos archivos
2. Filtra empleados activos de la triada
3. Realiza fuzzy matching con el directorio de Google Workspace
4. Calcula métricas del embudo de adopción
5. Genera reportes en `outputs/`

---

## 📤 Archivos de salida

Se generan en la carpeta `outputs/`:

| Archivo | Descripción |
|---------|-------------|
| `cruce_bases_triada.xlsx` | Excel plano con 4 hojas: Cruce Completo, Matches Dudosos, Sin Correo y Con Correo Sin Acceso. Ideal para realizar tablas dinámicas. |
| `reporte_analisis_triada.xlsx` | Excel ejecutivo con tablas formateadas y métricas consolidadas (cobertura, adopción y desglose temporal) con formato numérico nativo. |
| `reporte_triada.pdf` | PDF de alta calidad con 5 páginas para directivos. Incluye KPI, tablas ejecutivas, gráficos de embudo, brechas de creación, tasas de adopción, distribución de recencia y conclusiones (sin datos personales). |
| `matching_dudoso.xlsx` | (Retrocompatibilidad) Contiene únicamente los matches con similitud del 70% al 85% para revisión manual. |

---

## ⚙️ Configuración

Edita `config.py` para ajustar parámetros:

```python
# Filtrar solo empleados activos
SOLO_ACTIVOS = True

# Umbrales de fuzzy matching
UMBRAL_MATCHING = 85    # % para match seguro
UMBRAL_DUDOSO = 70      # % para match dudoso

# Nombres específicos de archivos (None = auto-detectar)
RRHH_FILE = None
USER_DOWNLOAD_FILE = None

# Fila de encabezados en RRHH (0-indexed)
RRHH_HEADER_ROW = 6
```

---

## 📂 Estructura del proyecto

```
fiscalia-correos-reporte/
├── pyproject.toml          # Configuración del paquete Python
├── requirements.txt        # Dependencias
├── README.md               # Este archivo
├── .gitignore              # Exclusiones de Git
├── config.py               # Parámetros configurables
├── src/
│   ├── __init__.py
│   ├── main.py             # Punto de entrada
│   ├── clean_output.py     # Limpia outputs/ (conserva .gitkeep)
│   ├── generar_datos_ejemplo.py # Genera datos de prueba
│   ├── data_loader.py      # Carga de archivos
│   ├── matcher.py          # Fuzzy matching
│   ├── analyzer.py         # Análisis de embudo
│   ├── excel_reporter.py   # Generación de Excel
│   └── pdf_reporter.py     # Generación de PDF
├── inputs/                 # Archivos de entrada
│   └── .gitkeep
└── outputs/                # Archivos generados
    └── .gitkeep
```

---

## 🔄 Reutilización

Para generar un nuevo reporte:
1. Reemplaza los archivos en `inputs/` con los datos actualizados
2. Ejecuta `python src/main.py`
3. Recoge los reportes en `outputs/`

- Usa **`reporte_triada.pdf`** como entregable ejecutivo ante fiscal general y vicefiscales.
- Usa **`cruce_bases_triada.xlsx`** cuando necesites el detalle nominal de personal sin correo o con correo sin acceso (hojas *Sin Correo* y *Con Correo Sin Acceso*).

No necesitas modificar código. Si la estructura de los archivos cambia, ajusta `config.py`.

---

## 📝 Licencia

Uso interno – Fiscalía General del Estado de Michoacán.
