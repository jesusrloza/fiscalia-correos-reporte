# Reporte de la Triada Investigadora

## Descripción

Analiza la adopción de correos institucionales en el personal operativo de:

- **AMP** – Agentes del Ministerio Público
- **PDI** – Policía de Investigación
- **SP** – Servicios Periciales (Peritos)

Cruza el listado de RRHH con Google Workspace mediante **fuzzy matching** de nombres y genera indicadores de cobertura, adopción y recencia de acceso.

## Comando

```bash
python src/reporte_triada.py
```

## Insumos

| Archivo | Descripción |
|---------|-------------|
| `rrhh.xlsx` | Personal con columnas Nombre, CURP, Puesto, Estatus, etc. |
| User Download | Exportación de Google Admin (CSV o Excel) |

## Salidas (`outputs/triada/`)

| Archivo | Audiencia |
|---------|-----------|
| `reporte_triada_YYYYMMDD.pdf` | Directivos – sin datos personales |
| `reporte_analisis_triada.xlsx` | Dirección – tablas ejecutivas |
| `cruce_bases_triada.xlsx` | TI/RRHH – detalle nominal |
| `matching_dudoso.xlsx` | Revisión manual de matches dudosos |

## Embudo de análisis

```
Personal activo triada
  └─ Con correo asignado (match RRHH ↔ Google)
      └─ Ha accedido al menos una vez
          └─ Última semana / mes / 6 meses / año / más de un año
```

## Configuración relevante (`config.py`)

- `PATRONES_TRIADA`, `EXCLUSIONES_PUESTO` – identificación de personal
- `UMBRAL_MATCHING`, `UMBRAL_DUDOSO`, `UMBRAL_APELLIDO` – fuzzy matching
- `SOLO_ACTIVOS`, `RRHH_HEADER_ROW` – filtros y formato RRHH
