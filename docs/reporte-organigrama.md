# Reporte de Organigrama y Correos de Área

## Descripción

Evalúa si las unidades del organigrama de la FGE cuentan con un **correo institucional de área** (no nominal de titular o colaborador), si está verificado en Google Workspace y si registra uso real.

## Comando

```bash
python src/report_organigrama.py
```

### Modos parciales

| Flag | Detiene el pipeline después de |
|------|-------------------------------|
| `--solo-carga` | Cargar consolidado y validar jerarquía |
| `--solo-clasificacion` | Clasificar correos (área vs. nominal) |
| `--sin-pdf` | Generar solo archivos Excel |

## Insumo principal

`FGE_Correos_Consolidado_v3.xlsx` – columnas:

- Unidad Responsable
- Unidad Ejecutora
- Unidad Informante
- Correos Verificados en Google

Los encabezados reales inician en la **fila 5** del Excel (`ORGANIGRAMA_HEADER_ROW = 4` en `config.py`).

### Reglas jerárquicas

Por cada renglón se toma la **unidad de menor nivel** disponible:

1. Unidad Informante (si existe y no es numérica)
2. Unidad Ejecutora (si existe y no es numérica)
3. Unidad Responsable

Los valores numéricos en Unidad Ejecutora (ej. `5`) son **contadores** de subáreas y se ignoran; el renglón se reporta al nivel de la columna anterior.

## Salidas (`outputs/organigrama/`)

| Archivo | Contenido |
|---------|-----------|
| `reporte_organigrama_YYYYMMDD.pdf` | Informe ejecutivo con KPIs y gráficos |
| `correos_clasificados.xlsx` | Clasificación por unidad y por correo |
| `cruce_organigrama.xlsx` | Detalle operativo con flags de embudo |
| `reporte_analisis_organigrama.xlsx` | Tablas ejecutivas |
| `sin_correo_area.xlsx` | Unidades sin correo de área o solo nominales |
| `correo_area_sin_acceso.xlsx` | Correos de área en Google sin login |
| `_debug/unidades_efectivas.csv` | Snapshot de carga para validación |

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
