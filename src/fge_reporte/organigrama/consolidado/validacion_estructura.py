"""Auditoría de calidad de datos en el Excel de estructura FGE."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import openpyxl
from unidecode import unidecode

from config import DOMINIOS_INSTITUCIONALES
from src.fge_reporte.organigrama.consolidado.estructura import (
    COLS,
    HOJA_ESTRUCTURA,
    RE_CORREO,
    _DOMAIN_TYPOS,
    _es_fila_resumen,
    leer_filas,
    limpiar,
    normalizar_email_institucional,
)
from src.fge_reporte.organigrama.email_parser import parsear_correos_celda

COLUMNAS_CORREO = ("correo", "alias")
TOTAL_REGISTROS_ESPERADO = 240

_COL_NUM_A_NOMBRE = {v: k for k, v in COLS.items()}
_RE_TOKEN_CORREO = re.compile(r"[^\s,;]+@[^\s,;]+")


def nombre_columna(num: int) -> str:
    return _COL_NUM_A_NOMBRE.get(num, f"col_{num}")


def _hallazgo(
    fila_excel: int,
    col_clave: str,
    codigo: str,
    severidad: str,
    mensaje: str,
    valor_actual: str | None = None,
    valor_sugerido: str | None = None,
    contexto: dict | None = None,
) -> dict:
    registro = {
        "fila_excel": fila_excel,
        "columna": col_clave,
        "columna_num": COLS[col_clave],
        "codigo": codigo,
        "severidad": severidad,
        "mensaje": mensaje,
        "valor_actual": valor_actual,
        "valor_sugerido": valor_sugerido,
    }
    if contexto:
        for clave in ("unidad_responsable", "unidad_ejecutora", "unidad_informante", "unidad_final"):
            if contexto.get(clave):
                registro[clave] = contexto[clave]
    return registro


def _dominio_de(email: str) -> str:
    return email.rsplit("@", 1)[-1] if "@" in email else ""


def _es_dominio_typo(email: str) -> bool:
    texto = email.strip().lower()
    return any(texto.endswith(typo) for typo in _DOMAIN_TYPOS)


def _emails_permisivos(valor: str) -> list[str]:
    vistos, unicos = set(), []
    for crudo in RE_CORREO.findall(str(valor)):
        norm = normalizar_email_institucional(crudo)
        if norm and norm not in vistos:
            vistos.add(norm)
            unicos.append(norm)
    return unicos


def _auditar_caracteres_invalidos(
    fila_excel: int,
    col_clave: str,
    valor: str,
    contexto: dict,
) -> list[dict]:
    """Detecta acentos u otros caracteres no ASCII en la parte local del correo."""
    hallazgos = []
    for token in _RE_TOKEN_CORREO.findall(valor):
        local = token.rsplit("@", 1)[0]
        if not any(ord(c) > 127 for c in local):
            continue
        sugerido = normalizar_email_institucional(unidecode(token).lower())
        hallazgos.append(_hallazgo(
            fila_excel, col_clave, "caracter_invalido_correo", "error",
            "El correo contiene caracteres no ASCII (p. ej. acentos) en la parte local.",
            valor_actual=token,
            valor_sugerido=sugerido or unidecode(token).lower(),
            contexto=contexto,
        ))
    return hallazgos


def auditar_celda_correo(
    fila_excel: int,
    col_clave: str,
    valor_raw,
    contexto: dict,
    correos_gw: set[str] | None = None,
) -> list[dict]:
    if valor_raw is None or str(valor_raw).strip().lower() in ("", "nan", "none"):
        return []

    valor = str(valor_raw).strip()
    hallazgos: list[dict] = []

    hallazgos.extend(_auditar_caracteres_invalidos(fila_excel, col_clave, valor, contexto))
    tiene_caracter_invalido = bool(hallazgos)

    if "@" in valor and not RE_CORREO.findall(valor):
        hallazgos.append(_hallazgo(
            fila_excel, col_clave, "correo_malformado", "error",
            "La celda contiene '@' pero no se detectó un correo válido.",
            valor_actual=valor,
            contexto=contexto,
        ))
        return hallazgos

    for crudo in RE_CORREO.findall(valor):
        crudo_lower = crudo.lower()
        norm = normalizar_email_institucional(crudo)

        if _es_dominio_typo(crudo_lower):
            hallazgos.append(_hallazgo(
                fila_excel, col_clave, "dominio_typo", "error",
                "Dominio con typo conocido; corregir a dominio institucional canónico.",
                valor_actual=crudo_lower,
                valor_sugerido=norm,
                contexto=contexto,
            ))

        dominio = _dominio_de(norm or crudo_lower)
        if dominio and dominio not in DOMINIOS_INSTITUCIONALES and not _es_dominio_typo(crudo_lower):
            hallazgos.append(_hallazgo(
                fila_excel, col_clave, "dominio_no_institucional", "error",
                f"Dominio '{dominio}' no es institucional válido.",
                valor_actual=crudo_lower,
                valor_sugerido=f"{crudo_lower.split('@')[0]}@{DOMINIOS_INSTITUCIONALES[0]}",
                contexto=contexto,
            ))

        if correos_gw is not None and norm and dominio in DOMINIOS_INSTITUCIONALES:
            if tiene_caracter_invalido:
                continue
            if norm not in correos_gw and crudo_lower not in correos_gw:
                hallazgos.append(_hallazgo(
                    fila_excel, col_clave, "propuesta_sin_gw", "info",
                    "Correo documentado en estructura pero no encontrado en User Download.",
                    valor_actual=norm,
                    contexto=contexto,
                ))
            elif crudo_lower not in correos_gw and norm in correos_gw and crudo_lower != norm:
                hallazgos.append(_hallazgo(
                    fila_excel, col_clave, "recuperable_normalizacion", "warning",
                    "Correo verificable en GW solo tras corregir el dominio en el Excel.",
                    valor_actual=crudo_lower,
                    valor_sugerido=norm,
                    contexto=contexto,
                ))

    if valor.count("@") >= 2:
        estrictos = parsear_correos_celda(valor)
        permisivos = _emails_permisivos(valor)
        if len(permisivos) > len(estrictos):
            hallazgos.append(_hallazgo(
                fila_excel, col_clave, "separador_faltante", "warning",
                "Varios correos en la celda sin separador explícito (coma, punto y coma o ' y ').",
                valor_actual=valor,
                valor_sugerido=", ".join(permisivos),
                contexto=contexto,
            ))

    return hallazgos


def _auditar_duplicado_columnas(fila_excel: int, correo, alias, contexto: dict) -> list[dict]:
    correos_correo = _emails_permisivos(str(correo or ""))
    correos_alias = _emails_permisivos(str(alias or ""))
    duplicados = set(correos_correo) & set(correos_alias)
    return [
        _hallazgo(
            fila_excel, "correo", "correo_duplicado_columnas", "warning",
            "El mismo correo aparece en las columnas correo y alias del renglón.",
            valor_actual=email,
            valor_sugerido="Eliminar el duplicado de una de las dos columnas.",
            contexto=contexto,
        )
        for email in sorted(duplicados)
    ]


def _leer_contexto_fila(ws, fila: int, estado: dict) -> tuple[dict, dict, bool]:
    """Lee celdas de una fila y devuelve (contexto, fila_dict, es_resumen)."""

    def celda(clave):
        return limpiar(ws.cell(row=fila, column=COLS[clave]).value)

    nuevo_ur = celda("unidad_responsable")
    nuevo_ue = celda("unidad_ejecutora")
    nuevo_ui = celda("unidad_informante")
    nuevo_uf = celda("unidad_final")
    id_ur = celda("id_ur")
    id_ue = celda("id_ue")

    # Evaluar totales con valores de la fila (sin forward-fill) para no contaminar estado.
    fila_cruda = {
        "id_unidad_responsable": id_ur,
        "unidad_responsable": nuevo_ur,
        "id_unidad_ejecutora": id_ue,
        "unidad_ejecutora": nuevo_ue,
        "unidad_informante": nuevo_ui,
        "unidad_final": nuevo_uf,
    }
    if _es_fila_resumen(fila_cruda):
        fila_cruda["fila_excel"] = fila
        return {}, fila_cruda, True

    if nuevo_ur:
        estado["ur"] = nuevo_ur
        estado["ue"] = estado["ui"] = estado["uf"] = None
    if nuevo_ue:
        estado["ue"] = nuevo_ue
        estado["ui"] = estado["uf"] = None
    if nuevo_ui:
        estado["ui"] = nuevo_ui
        estado["uf"] = None
    if nuevo_uf:
        estado["uf"] = nuevo_uf

    correo = celda("correo")
    alias = celda("alias")
    fila_dict = {
        "fila_excel": fila,
        "id_unidad_responsable": id_ur,
        "unidad_responsable": estado["ur"],
        "unidad_ejecutora": estado["ue"],
        "unidad_informante": estado["ui"],
        "unidad_final": estado["uf"],
        "correo": correo,
        "alias": alias,
    }
    contexto = {
        "unidad_responsable": estado["ur"],
        "unidad_ejecutora": estado["ue"],
        "unidad_informante": estado["ui"],
        "unidad_final": estado["uf"],
    }
    return contexto, fila_dict, False


def auditar_estructura(
    ruta_xlsx: Path,
    correos_gw: set[str] | None = None,
    total_esperado: int = TOTAL_REGISTROS_ESPERADO,
) -> dict:
    wb = openpyxl.load_workbook(ruta_xlsx, data_only=True)
    if HOJA_ESTRUCTURA in wb.sheetnames:
        ws = wb[HOJA_ESTRUCTURA]
    else:
        ws = wb.worksheets[0]

    hallazgos: list[dict] = []
    emails_globales: dict[str, list[int]] = defaultdict(list)
    estado = {"ur": None, "ue": None, "ui": None, "uf": None}

    for fila in range(2, ws.max_row + 1):
        contexto, fila_dict, es_resumen = _leer_contexto_fila(ws, fila, estado)

        if es_resumen:
            valor = " / ".join(
                filter(None, [
                    fila_dict.get("unidad_responsable"),
                    fila_dict.get("unidad_ejecutora"),
                ])
            )
            hallazgos.append(_hallazgo(
                fila, "unidad_responsable", "fila_resumen", "info",
                "Fila de totales del Excel; se omite en consolidado y reportes.",
                valor_actual=valor or None,
                valor_sugerido="No requiere corrección; el pipeline la ignora.",
            ))
            continue

        tiene_datos = any([
            fila_dict.get("unidad_responsable"),
            fila_dict.get("unidad_ejecutora"),
            fila_dict.get("unidad_informante"),
            fila_dict.get("unidad_final"),
            fila_dict.get("correo"),
            fila_dict.get("alias"),
        ])
        if not tiene_datos:
            continue

        correo = fila_dict.get("correo")
        alias = fila_dict.get("alias")

        for col in COLUMNAS_CORREO:
            valor = correo if col == "correo" else alias
            hallazgos.extend(auditar_celda_correo(fila, col, valor, contexto, correos_gw))

        hallazgos.extend(_auditar_duplicado_columnas(fila, correo, alias, contexto))

        for col in COLUMNAS_CORREO:
            valor = correo if col == "correo" else alias
            for email in _emails_permisivos(str(valor or "")):
                emails_globales[email].append(fila)

    wb.close()

    registros = leer_filas(ruta_xlsx)
    if len(registros) != total_esperado:
        hallazgos.append({
            "fila_excel": None,
            "columna": None,
            "columna_num": None,
            "codigo": "conteo_registros",
            "severidad": "warning",
            "mensaje": (
                f"El Excel tiene {len(registros)} renglones útiles; "
                f"se esperaban {total_esperado}."
            ),
            "valor_actual": str(len(registros)),
            "valor_sugerido": str(total_esperado),
        })

    for email, filas in sorted(emails_globales.items()):
        unicas = sorted(set(filas))
        if len(unicas) > 1:
            hallazgos.append({
                "fila_excel": unicas[0],
                "columna": "correo",
                "columna_num": COLS["correo"],
                "codigo": "correo_duplicado_global",
                "severidad": "info",
                "mensaje": f"Correo repetido en {len(unicas)} renglones: {', '.join(map(str, unicas))}.",
                "valor_actual": email,
                "valor_sugerido": "Revisar si la repetición es intencional.",
            })

    hallazgos.sort(key=lambda h: (
        h["fila_excel"] if h["fila_excel"] is not None else 99999,
        h.get("columna_num") or 0,
        h["codigo"],
    ))

    por_codigo = dict(Counter(h["codigo"] for h in hallazgos))
    return {
        "metadatos": {
            "fuente": str(ruta_xlsx.resolve()),
            "fecha_auditoria": datetime.now().isoformat(timespec="seconds"),
            "total_hallazgos": len(hallazgos),
            "total_registros": len(registros),
            "total_registros_esperado": total_esperado,
            "por_codigo": por_codigo,
            "google_provisto": correos_gw is not None,
        },
        "errores": hallazgos,
    }


def guardar_reporte(documento: dict, ruta_salida: Path) -> Path:
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta_salida, "w", encoding="utf-8") as fh:
        json.dump(documento, fh, ensure_ascii=False, indent=2)
    return ruta_salida


def imprimir_resumen(documento: dict, ruta_salida: Path) -> None:
    meta = documento["metadatos"]
    print("\n" + "=" * 64)
    print("  REPORTE DE ERRORES — ESTRUCTURA FGE V2")
    print("=" * 64)
    print(f"  Fuente                      : {Path(meta['fuente']).name}")
    print(f"  Registros en Excel          : {meta['total_registros']}")
    print(f"  Total hallazgos             : {meta['total_hallazgos']}")
    print(f"  Google Workspace            : {'sí' if meta['google_provisto'] else 'no'}")
    print("\n  Por código:")
    for codigo, cuenta in sorted(meta["por_codigo"].items()):
        print(f"    {codigo:<28} {cuenta}")
    print(f"\n  Archivo generado            : {ruta_salida}")
    print("=" * 64 + "\n")
