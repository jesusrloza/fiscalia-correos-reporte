# Dominio FGE

Reglas de negocio del cruce RRHH ↔ Google Workspace y de la nomenclatura de correos.

## Glosario

| Término | Significado |
|---------|-------------|
| **Triada** | Personal operativo AMP (MP), PDI y Perito (SP) |
| **Correo de área** | Cuenta institucional de la unidad; el titular puede cambiar |
| **Correo nominal** | Cuenta personal del titular o colaborador |
| **Unidad efectiva** | Unidad de análisis según nivel UR / UE / UI / UF |
| **Estado del cruce** | Calidad del match entre fuentes: `exacto`, `aproximado`, `sin_cruce` |
| **Cruce estructura** | Match ESTRUCTURA RRHH ↔ catálogo organigrama v5 |

## Cadena de identidad

Match RRHH ↔ GW, en este orden ([`identity_resolver.py`](../src/fge_reporte/core/identity_resolver.py)):

1. **CURP exacto** — cuando ambas fuentes tienen CURP válido (18 caracteres alfanuméricos)
2. **Nombre normalizado exacto**
3. **Fuzzy** — umbrales en [`config/dominio/umbrales.json`](../config/dominio/umbrales.json)
4. **Contexto org** — adscripción / OU como desempate (no aplica a triada)
5. **Sin cruce** — fila explícita en Excel con `Método de cruce: Sin cruce`

Columnas obligatorias en cruces: `Método de cruce`, `Similitud`, `Estado del cruce`.

Umbrales por defecto: matching 85, dudoso 70, apellido 80, cruce de unidad 70.

### Triada (personas RH → correo nominal)

El PDF y los Excel de `outputs/triada/` usan [`matcher.py`](../src/fge_reporte/triada/matcher.py), no el fallback `org` de `IdentityResolver`.

1. Clasificar el User Download con las mismas reglas área/nominal (sin tokens de organigrama).
2. Cruzar **solo cuentas nominales**. Un correo de área con el display name de la persona (`carpetas.zamora@` + nombre) no cuenta como cobertura.
3. Identidad, en este orden: **CURP exacto** (1:N) → **nombre normalizado exacto** (1:N) → **fuzzy** (un match; umbrales 85 / apellidos 80 / dudoso 70).
4. Los matches **dudosos** no entran a “con correo”.
5. Una persona de RH = un voto. Si tiene varios nominales (p. ej. `beatriz.ortega@` y `beatriz.ortega.c@`), **con correo** si existe alguno y **con acceso** si alguno tiene `Last Sign In` parseable.

| KPI del PDF | Qué cuenta |
|-------------|------------|
| Universo triada | Personal activo en RH con puesto AMP / PDI / Perito (menos exclusiones de mando) |
| Correos creados | Personas con al menos un correo **nominal** cruzado (incluye cuentas Suspended) |
| Con acceso | De esas, las que tienen al menos un ingreso registrado (no es Active vs Suspended en Admin) |

Suspender o eliminar por inactividad / status GW es alcance del [inventario GW](#inventario-gw-universo-user-download), no del PDF de triada.

---

## Clasificación área vs nominal

Separar correos que representan una **unidad del organigrama** de los que corresponden a **personas**.

| Correo | Clasificación |
|--------|---------------|
| `juridica.normativa.fa@fiscaliamichoacan.gob.mx` | Área |
| `mzamora@fiscaliamichoacan.gob.mx` | Nominal |
| `vinculacion@fiscaliamichoacan.gob.mx` | Área |
| `juan.perez@fiscaliamichoacan.gob.mx` | Nominal |
| `aesquivel.mp@fiscaliamichoacan.gob.mx` | Nominal (sufijo de rol) |
| `cjimmorelia@fiscaliamichoacan.gob.mx` | Área (acrónimo + región concatenados) |
| `criminalistica.sp@fiscaliamichoacan.gob.mx` | Área (unidad + sufijo de rol) |
| `a.navarro.sp@fiscaliamichoacan.gob.mx` | Nominal (persona + sufijo de rol) |

El módulo [`email_classifier.py`](../src/fge_reporte/organigrama/email_classifier.py) aplica reglas en este orden. Listas editables: [`config/dominio/clasificacion_correos.json`](../config/dominio/clasificacion_correos.json).

### 1. Palabras clave institucionales

Si el local-part contiene términos de `palabras_clave_correo_area` y tiene estructura de área → **área**.

### 2. Variantes nominales desde Google Admin

Desde `First Name` + `Last Name` de cada usuario en User Download:

- `inicial + apellido` → `mzamora`
- `nombre.apellido` → `juan.perez`
- `nombre.apellido.inicial_segundo_apellido` → `juan.perez.h`

Coincidencia → **nominal** (alta confianza). También se generan `inicial.apellido` (`a.navarro`) y apellidos con partículas compactadas (`de la o` → `delao`).

Si el **prefijo** parece persona, los segmentos siguientes no convierten el correo en área: `.mp`, `.periciales`, `.policia.uecs`, `.mp.morelia`, o la inicial del materno por colisión (`mario.delao.r`). El primer segmento institucional (`juridica…`, `carpetas.zamora`, `criminalistica.sp`) sigue siendo área: un sufijo de rol no hace nominal a una unidad.

Un acrónimo institucional pegado a una localidad (`cjimmorelia`, `cjimzamora`) es área, igual que `cjim.uruapan`. Un token de 4–12 letras solo se toma como inicial+apellido si coincide con una variante del User Download (`cbarrera`); `homicidios` o `contenidos` no.

### 3. Patrones nominales

| Patrón | Ejemplo |
|--------|---------|
| 5–9 letras sin punto, sin palabra de área | `nsalas`, `mzamora` |
| 2–3 segmentos alfabéticos | `lucia.carrillo`, `mario.delao.r` |
| Sufijos de rol (`sufijos_rol_nominal`) | `aesquivel.mp`, `amedina.periciales` |

### 4. Similitud con nombres de unidad

Se normalizan los nombres del organigrama y se comparan con el local-part (coincidencia estricta, prefijo o sufijo de token ≥ 6 caracteres).

### 5. Cola de revisión

Lo que no encaja con confianza va a la hoja **Dudosos** de `correos_clasificados.xlsx`.

Revisión: abrir Dudosos → verificar en Google Admin → si aplica, agregar `palabras_clave_correo_area` o `sufijos_rol_nominal` en el JSON.

### Regla por unidad (renglón)

| Situación | `tiene_correo_area` |
|-----------|---------------------|
| Solo nominales | No |
| Solo de área | Sí |
| Mixto (nominal + área) | Sí (se usan los de área para métricas) |
| Sin correo | No |

Las celdas de **Correos Verificados en Google** pueden traer varios correos separados por `,`, `;` o ` y `. El parser expande cada uno a una fila antes de clasificar. Las **Propuestas** no entran a esa clasificación: se usan en pendientes y `sin_correo_area`.

Un renglón del v5 puede mezclar área y nominal (`academica@…, cbarrera@…`). El catálogo **no redefine** la clase del correo: `cbarrera` sigue nominal.

---

## Inventario GW (universo User Download)

Reporte `inventario_gw` → `outputs/google_workspace/inventario_correos.xlsx`. Una fila por cada renglón del User Download (incluye suspendidos).

| Columna / hoja | Uso |
|----------------|-----|
| Clasificación | `area` / `nominal` / `dudoso` por local-part (mismas reglas de arriba) |
| En catálogo v5 | Aparece en Correos Verificados (guía, no cambia la clase) |
| Nominal en catálogo v5 | Nominal listado en el v5 (p. ej. usado como correo de la unidad) |
| Área con nombre de persona | Cuenta **de área** cuyo First/Last Name de GW es de persona |
| PersonaVariosCorreos | Personas con ≥ 2 correos (nombre GW de persona, CURP, titular v5). Un renglón por correo; flags de calidad |

Display name (First + Last Name):

| Caso | Ejemplo | ¿Marcar área con nombre de persona? |
|------|---------|-------------------------------------|
| A | `fiscalia.zamora@…` + María Zamora | Sí (corregir display a nombre de unidad) |
| B | `juan.perez@…` listado en v5 | No: es nominal, aunque se use como área |
| C | `zamora@…` + Fiscalía Regional Zamora | No: área con display de área |
| D | `jmontes.victimas@…` | No: nominal con sufijo de función |

Cruce con PERSONAL ACTIVO / ESTRUCTURA solo por CURP o nombre **exacto** (sin fuzzy). Si no hay RRHH, el inventario se genera igual.

El display name se evalúa con nombre **y** apellidos: `Adquisiciones / FGE`, `Denuncia / en Línea` y `Cloud-Sec-AV / Service Admin` son etiquetas de área, no personas.

### Personas con varios correos

Hoja **PersonaVariosCorreos**. Union-find sin fuzzy; solo clusters con ≥ 2 correos distintos. Universo completo (Active, Suspended, triada). No redefine `duplicados_por_persona` (ESTRUCTURA).

Aristas:

1. Mismo `nombre_norm_gw` en cuentas con display de **persona** (no se agrupa por display de área).
2. Mismo CURP válido (18 caracteres).
3. Titular v5 (`nombre` + paterno + materno) exacto: todos los Correos Verificados de cada renglón con ese titular. Sin titular, un renglón v5 con varios correos no es persona. `propuestas` no entran.

Ejemplo: `zcordero.ic`, `director.ic`, `institutodecapacitacion` (nombre GW) + `instituto@` (titular v5, display de área).

Flags: **Nombre incompleto** (< 3 tokens significativos), **Posible homónimo** (más de un CURP, o nombre incompleto con OU/adscripción distintas), **Ausente en GW** (solo en v5), **Titular en varios renglones v5**.

---

## Auditoría del catálogo v5

Calidad de datos del Excel de organigrama en `inputs/organigrama/`. Reporte `errores_estructura` (default `enabled: false`).

```bash
# Encender en config/reportes.yaml: errores_estructura.enabled: true
fiscalia-reporte run --solo errores_estructura
```

Si hay User Download en `inputs/google_workspace/`, el handler cruza también contra GW (`verificado_ausente_gw`, `propuesta_ya_en_gw`, `recuperable_normalizacion`). Si no hay GW, solo audita el Excel.

Salida: `outputs/organigrama/errores/errores_estructura_YYYYMMDD.json`.

Cada hallazgo: `fila_excel`, `columna`, `codigo`, `severidad`, `mensaje`, `valor_actual`, `valor_sugerido`, `unidad_*`.

### Catálogo de códigos

| Código | Severidad | Descripción |
|--------|-----------|-------------|
| `dominio_typo` | error | Typo de dominio (p. ej. `.go.mx` → `.gob.mx`) |
| `dominio_no_institucional` | error | Dominio fuera de los institucionales válidos |
| `correo_malformado` | error | Texto con `@` que no parsea como correo |
| `caracter_invalido_correo` | error | Acentos u otros no-ASCII en la parte local |
| `separador_faltante` | warning | Varios correos sin coma, `;` o ` y ` |
| `correo_duplicado_global` | info | Mismo correo en renglones distintos |
| `verificado_ausente_gw` | warning | En Correos Verificados pero no en User Download (solo con GW) |
| `propuesta_ya_en_gw` | info | Propuesta que ya existe en Google Admin (solo con GW) |
| `recuperable_normalizacion` | warning | Verificable en GW solo tras corregir dominio (solo con GW) |
| `nivel_inconsistente` | warning | Nivel Renglón no coincide con las unidades llenas |

Flujo: habilitar el reporte → corregir el Excel v5 en Drive → sustituir el archivo en `inputs/organigrama/` → `fiscalia-reporte run`.
