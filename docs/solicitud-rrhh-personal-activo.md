# Solicitud a RRHH: personal activo para correos institucionales

Texto de apoyo para el siguiente oficio a la Dirección General de Administración / Recursos Humanos. **No es el oficio firmado**: se copia y se adapta al formato institucional.

Propósito del insumo: cruzar la plantilla vigente con las cuentas de Google Workspace (adopción de correo, triada investigadora, inventario). **No se usa para nómina ni para cálculo de percepciones.**

Entregas previas que este pedido unifica:

| Archivo | Qué aportaba | Qué faltaba |
|---------|--------------|-------------|
| `PERSONAL ACTIVO.xlsx` | Plantilla vigente (puesto, adscripción, CURP, estatus) | Ruta orgánica completa |
| `UsuariosActivos RH.xlsx` | Ruta tipo `Unidad -> Subunidad -> … - 191`, teléfono, es titular | Quedó como corte anterior; el puesto ya no coincide con PA |
| `ESTRUCTURA.xlsx` | `CENTRO` (cargo-unidad) y categoría tabulador de mandos | Documento único, no se actualiza; se depreca para personal |

Hoy el sistema toma **puesto y adscripción de `PERSONAL ACTIVO.xlsx`** y pega, por CURP, una referencia vieja de rutas. Eso se queda desfasado en cuanto alguien cambia de área. El pedido es **un solo Excel** con ambos esquemas, de la misma fecha de corte.

---

## Forma del archivo

- Formato: `.xlsx`, **una sola hoja** de datos.
- Encabezados en la **fila 1** (sin filas de título ni membrete encima).
- Codificación Unicode (Excel estándar).
- Una persona = una fila; un CURP por fila.
- Solo personal **vigente** al día del corte (o, si incluyen bajas, `ESTATUS` distinto de `ACTIVO`).
- Nombre sugerido al enviar: `PERSONAL_ACTIVO_FGE_AAAAMMDD.xlsx`  
  Al depositarlo en el sistema se puede renombrar a `PERSONAL ACTIVO.xlsx`.

## Campos

### Obligatorios (ya venían en `PERSONAL ACTIVO.xlsx`)

| Encabezado | Definición | Regla |
|------------|------------|--------|
| `NO.` | Número de renglón | Entero consecutivo |
| `ADSCRIPCIÓN` | Unidad de primer nivel (dirección general, fiscalía, coordinación, vicefiscalía) | Texto; la misma etiqueta para quienes pertenecen a esa unidad |
| `LOCALIDAD` | Municipio o sede de adscripción | Ej. `MORELIA`, `URUAPAN` |
| `PATERNO` | Primer apellido | |
| `MATERNO` | Segundo apellido | Puede ir vacío |
| `NOMBRES` | Nombre(s) de pila | No concatenar apellidos aquí |
| `CURP` | Clave Única de Registro de Población | 18 caracteres alfanuméricos |
| `PUESTO` | Denominación del cargo vigente | Sin comillas inconsistentes: `PERITO A`, no `PERITO "A"` |
| `ESTATUS` | Situación laboral | Preferir `ACTIVO`. El encabezado debe decir **`ESTATUS`**, no `ESATUS` |
| `FECHA INGRESO` | Fecha de ingreso a la institución | Fecha Excel o `DD/MM/AAAA` |

### Pedir de más (traía `UsuariosActivos RH.xlsx`; sin esto seguimos usando un corte viejo)

| Encabezado | Definición | Regla |
|------------|------------|--------|
| `RUTA ORGANICA` | Ruta completa de la unidad, de mayor a menor | Separador ` -> `. Puede terminar en ` - ` y un identificador numérico, como en el archivo anterior. **Debe coincidir con la adscripción y el puesto actuales**, no con un corte previo |
| `REGION` | Región operativa, si es distinta de `LOCALIDAD` | Opcional si coincide con localidad |

### Deseables (traían ESTRUCTURA / UA)

| Encabezado | Definición |
|------------|------------|
| `CENTRO` | Nombre del cargo-unidad (el que en ESTRUCTURA era `CENTRO`, p. ej. `SUBDIRECTOR(A) DE LICITACION, DESARROLLO DE SOFTWARE Y QA`) |
| `CATEGORIA` | Código tabulador, si existe |
| `ES TITULAR` | `Sí` / `No` |
| `TELEFONO` | Teléfono laboral |

---

## Ejemplo ilustrativo (datos dummy, no son personas de la FGE)

Dos filas: una operativa (entra a triada AMP/PDI/Perito) y una de mando (no entra a triada).

| NO. | ADSCRIPCIÓN | LOCALIDAD | PATERNO | MATERNO | NOMBRES | CURP | PUESTO | ESTATUS | FECHA INGRESO | RUTA ORGANICA | REGION | CENTRO | CATEGORIA | ES TITULAR | TELEFONO |
|-----|-------------|-----------|---------|---------|---------|------|--------|---------|---------------|---------------|--------|--------|-----------|------------|----------|
| 1 | FISCALÍA REGIONAL | MORELIA | EJEMPLO | UNO | ANA MARÍA | XAXX010101MDFXXX09 | MINISTERIO PUBLICO A | ACTIVO | 01/02/2018 | Vicefiscalía de Operaciones y Coordinación Territorial -> Fiscalía Regional Morelia -> Unidad de Investigación - 101 | MORELIA | | | No | 4431111111 |
| 2 | DIRECCIÓN GENERAL DE TECNOLOGÍAS DE LA INFORMACIÓN, PLANEACIÓN Y ESTADÍSTICA | MORELIA | EJEMPLO | DOS | BRUNO | XBXX020202HDFXXX01 | SUBDIRECTOR A | ACTIVO | 16/02/2011 | Dirección General de Tecnologías de la Información, Planeación y Estadística -> Dirección de Tecnologías de la Información -> Subdirección de Innovación, Desarrollo y Seguridad Tecnológica - 229 | MORELIA | SUBDIRECTOR(A) DE INNOVACION, DESARROLLO Y SEGURIDAD TECNOLOGICA | 13120 | Sí | 4432222222 |

La fila 1 alimenta el universo triada (ministerio público). La fila 2 **no**: `SUBDIRECTOR` es mando. En ambos casos la `RUTA ORGANICA` detalla la `ADSCRIPCIÓN`; no se contradicen.

---

## Borrador de párrafo para el oficio

> Se solicita a esa Dirección un listado actualizado del personal vigente de la Fiscalía General del Estado, en archivo Excel de una sola hoja, para el análisis de adopción de correos institucionales a cargo de la Dirección General de Tecnologías de la Información, Planeación y Estadística.  
>  
> En entregas anteriores se recibieron `PERSONAL ACTIVO.xlsx` (plantilla y puesto vigentes) y `UsuariosActivos RH.xlsx` (ruta orgánica completa de cada persona). El segundo archivo es el único que permite ubicar la subdirección o unidad específica; el primero no la trae. Al ser cortes de fechas distintas, cruzarlos produce puestos desactualizados.  
>  
> Se pide **un solo archivo**, con fecha de corte única, que conserve las columnas de `PERSONAL ACTIVO.xlsx` y agregue al menos `RUTA ORGANICA` (breadcrumb `Unidad -> Subunidad -> …`), y de ser posible `CENTRO`, `CATEGORIA`, `ES TITULAR` y `TELEFONO`. Encabezados en la fila 1; CURP de 18 caracteres; puesto y ruta correspondientes a la adscripción actual. El detalle de columnas y un ejemplo con datos ficticios se anexa.

Anexo: esta misma nota, o una tabla con los encabezados de la sección “Campos”.

---

## Qué hace el sistema mientras tanto

Hasta que llegue el archivo unificado:

1. Se sustituye `inputs/rrhh/PERSONAL ACTIVO.xlsx` cuando RRHH mande uno nuevo (mismo nombre).
2. Las rutas, teléfono, titular, centro y categoría de julio 2026 viven en `inputs/rrhh/referencia/personal_referencia.xlsx` (una sola generación; no se regenera en cada corrida).
3. `UsuariosActivos RH.xlsx` está en `inputs/rrhh/archivo/` y el reporteador no lo lee.
4. `ESTRUCTURA.xlsx` sigue en la raíz **solo** para reportes de correos de área (`estructura_*`); no define el puesto de la plantilla completa.
