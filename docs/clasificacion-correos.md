# Clasificación de correos: área vs. nominal

## Objetivo

Separar correos institucionales que representan una **unidad del organigrama** de los que corresponden a **personas** (titular, colaborador, etc.).

Ejemplos:

| Correo | Clasificación |
|--------|---------------|
| `juridica.normativa.fa@fiscaliamichoacan.gob.mx` | Área |
| `mzamora@fiscaliamichoacan.gob.mx` | Nominal |
| `vinculacion@fiscaliamichoacan.gob.mx` | Área |
| `juan.perez@fiscaliamichoacan.gob.mx` | Nominal |
| `aesquivel.mp@fiscaliamichoacan.gob.mx` | Nominal (sufijo de rol) |

## Capas de clasificación

El módulo `src/fge_reporte/organigrama/email_classifier.py` aplica reglas en este orden:

### 1. Palabras clave institucionales

Si el local-part contiene términos configurados en `PALABRAS_CLAVE_CORREO_AREA` (`config.py`) y tiene estructura de área (segmentos con punto o longitud ≥ 10), se clasifica como **área**.

### 2. Variantes nominales desde Google Admin

Se generan variantes esperadas desde `First Name` + `Last Name` de cada usuario en User Download:

- `inicial + apellido` → `mzamora`
- `nombre.apellido` → `juan.perez`
- `nombre.apellido.inicial_segundo_apellido` → `juan.perez.h`

Si el local-part coincide con una variante, se clasifica como **nominal** (alta confianza).

### 3. Patrones nominales

| Patrón | Ejemplo |
|--------|---------|
| 5–9 letras sin punto, sin palabra de área | `nsalas`, `mzamora` |
| 2–3 segmentos cortos alfabéticos | `lucia.carrillo`, `alexis.martinez.f` |
| Sufijos de rol (`.mp`, `.sp`, `.fa`, etc.) | `aesquivel.mp` |

### 4. Similitud con nombres de unidad

Se normalizan los nombres del organigrama y se comparan con el local-part (coincidencia estricta, prefijo o sufijo de token ≥ 6 caracteres).

### 5. Cola de revisión

Correos que no encajan en ninguna regla con confianza van a la hoja **Dudosos** de `correos_clasificados.xlsx`.

## Revisión manual

1. Abrir `outputs/organigrama/correos_clasificados.xlsx` → hoja **Dudosos**
2. Verificar cada correo contra Google Admin
3. Si aplica, agregar palabras clave o patrones en `config.py`:
   - `PALABRAS_CLAVE_CORREO_AREA` para forzar área
   - Ajustar `SUFIJOS_ROL_NOMINAL` para roles institucionales en cuentas personales

## Regla por unidad (renglón)

| Situación | `tiene_correo_area` |
|-----------|---------------------|
| Solo nominales | No |
| Solo de área | Sí |
| Mixto (nominal + área) | Sí (se usan los de área para métricas) |
| Sin correo | No |

## Parseo de celdas multi-correo

Las celdas del consolidado pueden contener varios correos separados por `,`, `;` o ` y `.

El parser expande cada correo a una fila independiente antes de clasificar.
