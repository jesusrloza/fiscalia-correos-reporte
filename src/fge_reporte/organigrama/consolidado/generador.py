"""Generación del consolidado de correos de organigrama (v4)."""
from pathlib import Path

import openpyxl

from src.fge_reporte.organigrama.consolidado.estructura import (
    RE_CORREO,
    cargar_estructura_json,
    extraer_correos,
    extraer_estructura_json,
    normalizar_email_institucional,
)
from src.fge_reporte.organigrama.consolidado.excel_theme import (
    escribir_consolidado_excel,
    title_case_es,
)


def _correos_registro(registro: dict) -> list[str]:
    """Correos del renglón normalizados, sin duplicados, orden estable."""
    if registro.get("correos_detectados"):
        crudos = registro["correos_detectados"]
    else:
        crudos = extraer_correos(
            " ".join(filter(None, [registro.get("correo"), registro.get("alias")]))
        )
    vistos, unicos = set(), []
    for c in crudos:
        norm = normalizar_email_institucional(c)
        if norm and norm not in vistos:
            vistos.add(norm)
            unicos.append(norm)
    return unicos


def _correos_crudos_registro(registro: dict) -> list[str]:
    """Correos tal como aparecen en estructura (sin normalizar), para estadísticas."""
    texto = " ".join(filter(None, [registro.get("correo"), registro.get("alias")]))
    if not texto:
        return []
    encontrados = [c.lower() for c in RE_CORREO.findall(str(texto))]
    vistos, unicos = set(), []
    for c in encontrados:
        if c not in vistos:
            vistos.add(c)
            unicos.append(c)
    return unicos


def cargar_correos_google(ruta: Path) -> set[str]:
    wb = openpyxl.load_workbook(ruta, data_only=True, read_only=True)
    ws = wb.active
    encabezados = [str(c.value).strip() if c.value else "" for c in ws[1]]
    col_correo = next(
        (i for i, h in enumerate(encabezados) if h.lower().startswith("email address")),
        None,
    )
    if col_correo is None:
        wb.close()
        raise ValueError("No se encontró la columna 'Email Address [Required]' en el archivo de Google.")

    correos: set[str] = set()
    for fila in ws.iter_rows(min_row=2, values_only=True):
        if col_correo < len(fila) and fila[col_correo]:
            for c in extraer_correos(str(fila[col_correo])):
                correos.add(c)
    wb.close()
    return correos


def construir_filas_v4(estructura: dict, correos_google: set[str]) -> list[dict]:
    filas = []
    for registro in estructura["registros_planos"]:
        correos_registro = _correos_registro(registro)
        verificados = [c for c in correos_registro if c in correos_google]
        filas.append({
            "Unidad Responsable": title_case_es(registro.get("unidad_responsable")),
            "Unidad Ejecutora": title_case_es(registro.get("unidad_ejecutora")),
            "Unidad Informante": title_case_es(registro.get("unidad_informante")),
            "Unidad Final": title_case_es(registro.get("unidad_final")),
            "Nombre(s)": title_case_es(registro.get("nombre")),
            "Ap. Paterno": title_case_es(registro.get("apellido_paterno")),
            "Ap. Materno": title_case_es(registro.get("apellido_materno")),
            "Nivel Renglón": (registro.get("nivel_renglon") or "").upper(),
            "Correos Verificados en Google": ", ".join(verificados),
        })
    return filas


def calcular_stats_correos(estructura: dict, correos_google: set[str]) -> dict:
    """Estadísticas de propuestas vs. verificados y correos recuperados por normalización."""
    propuestas: set[str] = set()
    verificados: set[str] = set()
    recuperados = 0

    for registro in estructura["registros_planos"]:
        for crudo in _correos_crudos_registro(registro):
            norm = normalizar_email_institucional(crudo)
            if not norm:
                continue
            if norm in correos_google:
                verificados.add(norm)
                if crudo != norm:
                    recuperados += 1
            elif crudo not in correos_google:
                propuestas.add(norm)

    return {
        "correos_estructura_unicos": len(propuestas) + len(verificados),
        "correos_verificados_unicos": len(verificados),
        "correos_propuesta_unicos": len(propuestas),
        "correos_recuperados_normalizacion": recuperados,
    }


def validar_filas(
    filas: list[dict],
    total_esperado: int = 240,
    stats_correos: dict | None = None,
) -> dict:
    con_correo = sum(1 for f in filas if f.get("Correos Verificados en Google"))
    sin_correo = len(filas) - con_correo
    tiene_extincion = any(
        "dominio" in str(f.get("Unidad Informante", "")).lower()
        or "dominio" in str(f.get("Unidad Final", "")).lower()
        for f in filas
    )
    stats = {
        "total": len(filas),
        "esperado": total_esperado,
        "completo": len(filas) == total_esperado,
        "con_correo": con_correo,
        "sin_correo": sin_correo,
        "tiene_extincion_dominio": tiene_extincion,
    }
    if stats_correos:
        stats.update(stats_correos)
    return stats


def imprimir_resumen(stats: dict, ruta_salida: Path) -> None:
    print("\n" + "=" * 64)
    print("  RESUMEN CONSOLIDADO ORGANIGRAMA — FGE MICHOACÁN (v4)")
    print("=" * 64)
    print(f"  Registros totales           : {stats['total']}")
    print(f"  Esperados (estructura)      : {stats['esperado']}")
    print(f"  Con correo en Google        : {stats['con_correo']}")
    print(f"  Sin correo en Google        : {stats['sin_correo']}")
    if "correos_verificados_unicos" in stats:
        print(f"  Correos únicos verificados  : {stats['correos_verificados_unicos']}")
        print(f"  Propuestas sin match en GW  : {stats['correos_propuesta_unicos']}")
        print(f"  Recuperados (norm. dominio) : {stats['correos_recuperados_normalizacion']}")
    print(f"  Extinción de Dominio        : {'sí' if stats['tiene_extincion_dominio'] else 'NO'}")
    print(f"  Completitud                 : {'OK' if stats['completo'] else 'REVISAR'}")
    print(f"  Archivo generado            : {ruta_salida}")
    print("=" * 64 + "\n")


def generar_consolidado(
    ruta_estructura_json: Path,
    ruta_google: Path,
    ruta_salida: Path,
    total_esperado: int = 240,
) -> dict:
    estructura = cargar_estructura_json(ruta_estructura_json)
    correos_google = cargar_correos_google(ruta_google)
    filas = construir_filas_v4(estructura, correos_google)
    stats_correos = calcular_stats_correos(estructura, correos_google)
    stats = validar_filas(filas, total_esperado=total_esperado, stats_correos=stats_correos)
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    escribir_consolidado_excel(
        filas,
        ruta_salida,
        total_google=len(correos_google),
        con_verificados=stats["con_correo"],
    )
    imprimir_resumen(stats, ruta_salida)
    return stats


def extraer_y_generar(
    ruta_estructura_xlsx: Path,
    ruta_google: Path,
    ruta_json: Path,
    ruta_salida: Path,
    total_esperado: int = 240,
) -> dict:
    extraer_estructura_json(ruta_estructura_xlsx, ruta_json)
    return generar_consolidado(ruta_json, ruta_google, ruta_salida, total_esperado=total_esperado)
