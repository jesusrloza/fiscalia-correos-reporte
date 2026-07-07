# Catálogo de insumos

Fichas de los archivos externos que consume el repositorio. Actualizar al cambiar fuentes de datos.

## Estructura de carpetas

```
inputs/
  google_workspace/   User_Download_*.xlsx
  rrhh/               UsuariosActivos RH.xlsx, ESTRUCTURA.xlsx
  organigrama/        FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx
```

Los archivos en la raíz de `inputs/` siguen detectándose durante la transición (preferir carpetas semánticas).

---

## Insumos externos

### User_Download_*.xlsx

| Campo | Valor |
|-------|-------|
| **Origen** | Exportación Google Admin (Workspace) |
| **Ubicación** | `inputs/google_workspace/` |
| **Frecuencia** | Mensual o cuando haya cambios en GW |
| **Fuente de verdad para** | Cuentas que existen realmente en GW |

**Columnas clave:** Email Address, First/Last Name, Org Unit Path, Department, Last Sign In, Status.

**Limitaciones:** Muchos campos incompletos o genéricos por creación urgente de cuentas.

**Consumido por:** `reporte_triada`, `generar_consolidado_organigrama`, `reporte_organigrama`, `reporte_estructura`, `reporte_politicas`, `generar_carga_masiva_gw`, `generar_correccion_masiva_gw`.

---

### UsuariosActivos RH.xlsx

| Campo | Valor |
|-------|-------|
| **Origen** | RRHH FGE |
| **Ubicación** | `inputs/rrhh/` |
| **Header** | Fila 6 (`RRHH_HEADER_ROW` en config.py) |
| **Frecuencia** | Mensual |

**Columnas clave:** Nombre(s), Paterno, Materno, CURP, Puesto, Estatus, Categoría, Adscripción.

**Consumido por:** `reporte_triada`, `reporte_politicas`.

---

### FGE-DGTIPE-SEGURIDAD-CORREO-Estructura-2026-V2.xlsx

| Campo | Valor |
|-------|-------|
| **Origen** | DGTIPE / Seguridad — propuesta de organigrama y nomenclatura |
| **Ubicación** | `inputs/organigrama/` |
| **Frecuencia** | Cuando cambie estructura o nomenclatura |

**Contenido:** Renglones UR/UE/UI/UF con correos y alias propuestos (mezcla realidad + propuesta).

**Limitaciones:** No es fuente de verdad de GW; requiere cruce con User Download.

**Consumido por:** `generar_consolidado_organigrama`, `reporte_estructura` (crosswalk), `reporte_politicas`.

---

### ESTRUCTURA.xlsx

| Campo | Valor |
|-------|-------|
| **Origen** | RRHH — plantilla de titulares en cargos de estructura |
| **Ubicación** | `inputs/rrhh/` |
| **Frecuencia** | Cuando cambie plantilla de mandos |

**Columnas:** centro, adscripción, localidad, puesto, categoría, nombres, paterno, materno, CURP.

**Consumido por:** `reporte_estructura`, enriquecimiento de `sin_correo_area.xlsx`, `reporte_politicas`.

---

## Intermedios (generados en outputs/, no en inputs/)

| Archivo | Ubicación | Generado por | Consumido por |
|---------|-----------|--------------|---------------|
| `estructura_fge.json` | `outputs/intermedios/organigrama/` | `generar_consolidado_organigrama` | mismo script |
| `FGE_Correos_Organigrama_Consolidado_v4.xlsx` | `outputs/intermedios/organigrama/` | `generar_consolidado_organigrama` | `reporte_organigrama` |

---

## Glosario de términos

| Término | Significado |
|---------|-------------|
| **Unidad Efectiva** | Unidad de análisis según nivel configurado (UR, UE, UI, UF) |
| **Correo de Área** | Cuenta institucional de la unidad, no nominal de titular |
| **Correo Nominal** | Cuenta personal del titular/colaborador |
| **Estado crosswalk** | Calidad del match ESTRUCTURA ↔ V2: exacto, fuzzy, sin_match |
| **Universo** | Renglones incluidos según `ORGANIGRAMA_NIVEL` (default UI) |
| **Triada** | Personal operativo MP, PDI y Perito |

---

## Matriz insumo → pipeline

| Insumo | Triada | Consolidado | Organigrama | Estructura | Políticas |
|--------|--------|-------------|-------------|------------|-----------|
| User Download | ✓ | ✓ | ✓ | ✓ | ✓ |
| UsuariosActivos RH | ✓ | — | — | — | ✓ |
| V2 Estructura | — | ✓ | (vía consolidado) | ✓ | ✓ |
| ESTRUCTURA.xlsx | — | — | (enriquecimiento) | ✓ | ✓ |
| Consolidado v4 | — | — | ✓ | — | ✓ |
