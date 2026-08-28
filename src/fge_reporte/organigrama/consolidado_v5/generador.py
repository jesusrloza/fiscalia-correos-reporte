"""Generación del consolidado de organigrama v5."""
from __future__ import annotations

from pathlib import Path

from src.fge_reporte.organigrama.consolidado.estructura import normalizar_email_institucional
from src.fge_reporte.organigrama.consolidado.excel_theme import title_case_es
from src.fge_reporte.organigrama.consolidado.generador import cargar_correos_google
from src.fge_reporte.organigrama.consolidado_v5.excel import escribir_consolidado_v5
from src.fge_reporte.organigrama.consolidado_v5.expansion import (
    canonicalizar_region,
    expandir_desde_gw,
    region_desde_local,
)
from src.fge_reporte.organigrama.consolidado_v5.ids import asignar_ids_arbol
from src.fge_reporte.organigrama.consolidado_v5.lector import leer_todas_pestanias


def _norm_clave(valor) -> str:
    return (valor or "").strip().lower()


def _unicos(correos: list[str]) -> list[str]:
    vistos, out = set(), []
    for c in correos:
        n = normalizar_email_institucional(c)
        if n and n not in vistos:
            vistos.add(n)
            out.append(n)
    return out


def partir_correos(correos_v2: list[str], correos_gw: set[str]) -> tuple[list[str], list[str]]:
    unicos = _unicos(correos_v2)
    verificados = [c for c in unicos if c in correos_gw]
    propuestas = [c for c in unicos if c not in correos_gw]
    return verificados, propuestas


def _clave_unidad_fila(fila: dict) -> tuple:
    return (
        _norm_clave(fila.get("unidad_responsable")),
        _norm_clave(fila.get("unidad_ejecutora")),
        _norm_clave(fila.get("unidad_informante")),
        _norm_clave(fila.get("unidad_final")),
        _norm_clave(fila.get("region")),
    )


def _fusionar_misma_unidad(filas: list[dict]) -> list[dict]:
    """Une renglones de la misma unidad/región y combina correos y titular."""
    indice: dict[tuple, int] = {}
    out: list[dict] = []
    for fila in filas:
        clave = _clave_unidad_fila(fila)
        if clave in indice:
            dest = out[indice[clave]]
            dest["correos_v2"] = _unicos((dest.get("correos_v2") or []) + (fila.get("correos_v2") or []))
            dest["correos_verificados"] = _unicos(
                (dest.get("correos_verificados") or []) + (fila.get("correos_verificados") or [])
            )
            dest["propuestas"] = [
                c for c in _unicos((dest.get("propuestas") or []) + (fila.get("propuestas") or []))
                if c not in dest["correos_verificados"]
            ]
            for campo in ("nombre", "apellido_paterno", "apellido_materno"):
                if not dest.get(campo) and fila.get(campo):
                    dest[campo] = fila[campo]
            continue
        indice[clave] = len(out)
        out.append(dict(fila))
    return out


def _ordenar_por_id(filas: list[dict]) -> list[dict]:
    def clave(f):
        ident = str(f.get("id") or "0")
        try:
            if "~" in ident:
                base, extra = ident.split("~", 1)
                return tuple(int(p) for p in base.split(".")) + (1000 + int(extra),)
            return tuple(int(p) for p in ident.split("."))
        except ValueError:
            return (0,)
    return sorted(filas, key=clave)


def _emails_fila(fila: dict) -> set[str]:
    emails = set()
    for clave in ("correos_verificados", "propuestas", "correos_v2"):
        for c in fila.get(clave) or []:
            n = normalizar_email_institucional(c)
            if n:
                emails.add(n)
    return emails


def _inferir_region(fila: dict) -> dict:
    fila = dict(fila)
    if fila.get("region"):
        fila["region"] = canonicalizar_region(fila["region"])
        return fila
    for c in list(fila.get("correos_v2") or []) + list(fila.get("correos_verificados") or []):
        local = normalizar_email_institucional(c).split("@")[0]
        nombre = region_desde_local(local)
        if nombre:
            fila["region"] = nombre
            break
    return fila


def _deduplicar(filas: list[dict]) -> list[dict]:
    """Conserva la primera fila; omite satélite si todos sus correos ya están cubiertos."""
    cubiertos: set[str] = set()
    claves: set[tuple] = set()
    out = []
    for fila in filas:
        emails = _emails_fila(fila)
        clave = (
            _norm_clave(fila.get("unidad_responsable")),
            _norm_clave(fila.get("unidad_ejecutora")),
            _norm_clave(fila.get("unidad_informante")),
            _norm_clave(fila.get("unidad_final")),
            _norm_clave(fila.get("region")),
        )
        if emails and emails <= cubiertos:
            continue
        if not emails and clave in claves:
            continue
        cubiertos |= emails
        claves.add(clave)
        out.append(fila)
    return out


def _insertar_cerca_de_padre(filas: list[dict], extras: list[dict]) -> list[dict]:
    resultado = list(filas)
    for extra in extras:
        padre = (
            _norm_clave(extra.get("unidad_responsable")),
            _norm_clave(extra.get("unidad_ejecutora")),
        )
        idx = None
        for i, f in enumerate(resultado):
            if (
                _norm_clave(f.get("unidad_responsable")),
                _norm_clave(f.get("unidad_ejecutora")),
            ) == padre:
                idx = i
        if idx is None:
            resultado.append(extra)
        else:
            resultado.insert(idx + 1, extra)
    return resultado


def construir_filas_v5(
    filas_v2: list[dict],
    correos_gw: set[str],
    df_gw=None,
) -> list[dict]:
    preparadas = []
    for fila in filas_v2:
        fila = _inferir_region(dict(fila))
        verif, prop = partir_correos(fila.get("correos_v2") or [], correos_gw)
        fila["correos_verificados"] = verif
        fila["propuestas"] = prop
        preparadas.append(fila)

    preparadas = _fusionar_misma_unidad(_deduplicar(preparadas))
    extras = expandir_desde_gw(preparadas, correos_gw, df_gw=df_gw)
    extras = [_inferir_region(e) for e in extras]
    combinadas = _insertar_cerca_de_padre(preparadas, extras)
    combinadas = _fusionar_misma_unidad(_deduplicar(combinadas))
    return _ordenar_por_id(asignar_ids_arbol(combinadas))


def fila_a_excel(fila: dict) -> dict:
    return {
        "ID": fila.get("id") or "",
        "Unidad Responsable": title_case_es(fila.get("unidad_responsable")),
        "Unidad Ejecutora": title_case_es(fila.get("unidad_ejecutora")),
        "Unidad Informante": title_case_es(fila.get("unidad_informante")),
        "Unidad Final": title_case_es(fila.get("unidad_final")),
        "Región": title_case_es(fila.get("region")),
        "Nombre(s)": title_case_es(fila.get("nombre")),
        "Ap. Paterno": title_case_es(fila.get("apellido_paterno")),
        "Ap. Materno": title_case_es(fila.get("apellido_materno")),
        "Nivel Renglón": (fila.get("nivel_renglon") or "").upper(),
        "Correos Verificados en Google": ", ".join(fila.get("correos_verificados") or []),
        "Propuestas": ", ".join(fila.get("propuestas") or []),
        "Origen": fila.get("origen") or "",
    }


def calcular_stats(filas: list[dict], total_google: int) -> dict:
    con_correo = sum(1 for f in filas if f.get("correos_verificados"))
    con_propuestas = sum(1 for f in filas if f.get("propuestas"))
    inferidos = sum(1 for f in filas if (f.get("origen") or "") == "inferido_GW")
    return {
        "total": len(filas),
        "con_correo": con_correo,
        "sin_correo": len(filas) - con_correo,
        "con_propuestas": con_propuestas,
        "inferidos": inferidos,
        "total_google": total_google,
    }


def imprimir_resumen(stats: dict, ruta_salida: Path) -> None:
    print("\n" + "=" * 64)
    print("  RESUMEN CONSOLIDADO ORGANIGRAMA — FGE MICHOACÁN (v5)")
    print("=" * 64)
    print(f"  Registros totales           : {stats['total']}")
    print(f"  Con correo en Google        : {stats['con_correo']}")
    print(f"  Sin correo en Google        : {stats['sin_correo']}")
    print(f"  Con propuestas (no en GW)   : {stats['con_propuestas']}")
    print(f"  Filas inferidas desde GW    : {stats['inferidos']}")
    print(f"  Cuentas Google Admin        : {stats['total_google']}")
    print(f"  Archivo generado            : {ruta_salida}")
    print("=" * 64 + "\n")


def generar_consolidado_v5(
    ruta_estructura_xlsx: Path,
    ruta_google: Path,
    ruta_salida: Path,
    df_gw=None,
    verbose: bool = True,
) -> dict:
    filas_v2 = leer_todas_pestanias(ruta_estructura_xlsx)
    correos_gw = cargar_correos_google(ruta_google)
    filas = construir_filas_v5(filas_v2, correos_gw, df_gw=df_gw)
    stats = calcular_stats(filas, total_google=len(correos_gw))
    excel_filas = [fila_a_excel(f) for f in filas]
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    escribir_consolidado_v5(excel_filas, ruta_salida, stats)
    if verbose:
        imprimir_resumen(stats, ruta_salida)
    stats["salida"] = ruta_salida
    return stats
