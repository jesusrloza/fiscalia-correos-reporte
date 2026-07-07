# Reporte de Organigrama y Correos de Área

## Descripción

Evalúa si las unidades del organigrama de la FGE cuentan con un **correo institucional de área** (no nominal de titular o colaborador), si está verificado en Google Workspace y si registra uso real.

## Comando

```bash
python src/reporte_organigrama.py
```

### Modos parciales

| Flag | Detiene el pipeline después de |
|------|-------------------------------|
| `--solo-carga` | Cargar consolidado y validar jerarquía |
| `--solo-clasificacion` | Clasificar correos (área vs. nominal) |
| `--sin-pdf` | Generar solo archivos Excel |
| `--nivel UI` | Nivel de unidad efectiva: `UR`, `UE`, `UI` (default) o `UF` |

## Insumo principal

`outputs/intermedios/organigrama/FGE_Correos_Organigrama_Consolidado_v4.xlsx` – columnas:

- Unidad Responsable, Ejecutora, Informante, Final
- Nombre(s), Ap. Paterno, Ap. Materno
- Nivel Renglón (profundidad del renglón en estructura: UR, UE, UI o UF)
- Correos Verificados en Google

Los encabezados reales inician en la **fila 5** del Excel (`ORGANIGRAMA_HEADER_ROW = 4` en `config.py`).

Para generar el consolidado v4, ver [consolidado-organigrama.md](consolidado-organigrama.md).

### Reglas jerárquicas

El nivel de análisis es configurable (`ORGANIGRAMA_NIVEL` en `config.py` o `--nivel` en CLI). Por defecto: **Unidad Informante (UI)**.

| Nivel | Unidad efectiva | Fallback si vacío/contador |
|-------|-----------------|---------------------------|
| `UF` | Unidad Final | UI → UE → UR |
| `UI` | Unidad Informante | UE → UR |
| `UE` | Unidad Ejecutora | UR |
| `UR` | Unidad Responsable | — |

Los valores numéricos en columnas de unidad (ej. `5`) son **contadores** de subáreas y se ignoran.

### Universo del reporte vs. filas del consolidado

El consolidado v4 tiene **una fila por renglón de estructura** (p. ej. 240). El KPI **UNIVERSO** del PDF y las métricas de cobertura usan solo los renglones dentro del ámbito del nivel configurado:

| Nivel configurado | Renglones incluidos en universo |
|-------------------|--------------------------------|
| `UR` | Solo renglones de profundidad UR |
| `UE` | Renglones UR + UE |
| `UI` | Renglones UR + UE + UI (excluye UF) |
| `UF` | Todos los renglones |

La columna `Nivel Renglón` del consolidado indica la profundidad de cada fila. Con `--nivel UI` (default), el universo excluye las ~70 filas UF; el detalle completo sigue en `cruce_organigrama.xlsx`.

Regenerar el consolidado tras actualizar la estructura para que `Nivel Renglón` esté presente.

## Salidas (`outputs/organigrama/`)

| Archivo | Contenido |
|---------|-----------|
| `reporte_organigrama_YYYYMMDD.pdf` | Informe ejecutivo con KPIs y gráficos |
| `correos_clasificados.xlsx` | Clasificación por unidad y por correo |
| `cruce_organigrama.xlsx` | Detalle operativo con flags de embudo |
| `reporte_analisis_organigrama.xlsx` | Tablas ejecutivas |
| `correo_area_sin_acceso.xlsx` | Correos de área en Google sin login (universo activo) |
| `sin_correo_area.xlsx` | Unidades sin correo de área en el universo activo |
| `unidades_efectivas.csv` | Snapshot de carga para validación (solo con `--debug`, en `outputs/intermedios/organigrama/`) |

## Embudo de análisis

```
Total unidades del organigrama
  └─ Con al menos un correo de área identificado
      └─ Correo de área verificado en Google Admin
          └─ Ha accedido al menos una vez
              └─ Desglose temporal de recencia
```

## Métricas clave

- **Cobertura de correo de área:** % de unidades con al menos un correo clasificado como de área
- **Solo nominal:** unidades que solo tienen correo personal del titular/colaborador
- **Brecha de provisión:** correo de área documentado pero no hallado en GW (caso raro si el consolidado ya está verificado)
- **Brecha de adopción:** correo de área en GW sin `last_sign_in`

## Cruce con Google

A diferencia de la triada, el organigrama cruza por **dirección de correo** (join exacto), no por nombre.

Ver [clasificacion-correos.md](clasificacion-correos.md) para las reglas de clasificación nominal vs. área.
