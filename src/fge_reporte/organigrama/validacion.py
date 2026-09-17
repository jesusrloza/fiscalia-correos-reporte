"""Auditoría de calidad de datos del catálogo de organigrama v5."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd
from unidecode import unidecode

from config import DOMINIOS_INSTITUCIONALES
from src.fge_reporte.organigrama.email_parser import (
    RE_CORREO,
    _DOMAIN_TYPOS,
    extraer_correos,
    normalizar_email_institucional,
    parsear_correos_celda,
)
from src.fge_reporte.organigrama.hierarchy import es_unidad_valida
from src.fge_reporte.organigrama.loader import cargar_organigrama, detectar_header_row

COLUMNAS_CORREO = ("correos_raw", "propuestas")
_RE_TOKEN_CORREO = re.compile(r"[^\s,;]+@[^\s,;]+")

_NIVEL_ESPERADO = (
    ("unidad_final", "UF"),
    ("unidad_informante", "UI"),
    ("unidad_ejecutora", "UE"),
    ("unidad_responsable", "UR"),
)


def _hallazgo(
    fila_excel: int | None,
    col_clave: str | None,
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
    return extraer_correos(valor)


def _contexto_fila(row: pd.Series) -> dict:
    return {
        "unidad_responsable": row.get("unidad_responsable"),
        "unidad_ejecutora": row.get("unidad_ejecutora"),
        "unidad_informante": row.get("unidad_informante"),
        "unidad_final": row.get("unidad_final"),
    }


def _auditar_caracteres_invalidos(
    fila_excel: int,
    col_clave: str,
    valor: str,
    contexto: dict,
) -> list[dict]:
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
            en_gw = norm in correos_gw or crudo_lower in correos_gw
            if col_clave == "correos_raw" and not en_gw:
                hallazgos.append(_hallazgo(
                    fila_excel, col_clave, "verificado_ausente_gw", "warning",
                    "Marcado como verificado en Google pero no está en el User Download.",
                    valor_actual=norm,
                    contexto=contexto,
                ))
            elif col_clave == "propuestas" and en_gw:
                hallazgos.append(_hallazgo(
                    fila_excel, col_clave, "propuesta_ya_en_gw", "info",
                    "La propuesta ya existe en Google Admin; conviene pasarla a Correos Verificados.",
                    valor_actual=norm,
                    contexto=contexto,
                ))
            elif (
                col_clave == "correos_raw"
                and crudo_lower not in correos_gw
                and norm in correos_gw
                and crudo_lower != norm
            ):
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


def _nivel_esperado(row: pd.Series) -> str:
    for col, nivel in _NIVEL_ESPERADO:
        if es_unidad_valida(row.get(col)):
            return nivel
    return "UR"


def auditar_estructura(
    ruta_xlsx: Path,
    correos_gw: set[str] | None = None,
) -> dict:
    header_row = detectar_header_row(ruta_xlsx)
    df = cargar_organigrama(ruta=ruta_xlsx)

    hallazgos: list[dict] = []
    emails_globales: dict[str, list[int]] = defaultdict(list)

    for _, row in df.iterrows():
        fila = int(row.get("fila_excel") or (header_row + 2 + row.get("id_renglon", 0)))
        contexto = _contexto_fila(row)

        for col in COLUMNAS_CORREO:
            valor = row.get(col)
            hallazgos.extend(auditar_celda_correo(fila, col, valor, contexto, correos_gw))
            for email in extraer_correos(valor or ""):
                emails_globales[email].append(fila)

        esperado = _nivel_esperado(row)
        actual = str(row.get("nivel_renglon") or "").upper()
        if actual and esperado and actual != esperado:
            hallazgos.append(_hallazgo(
                fila, "nivel_renglon", "nivel_inconsistente", "warning",
                f"Nivel Renglón es {actual} pero las unidades llenas corresponden a {esperado}.",
                valor_actual=actual,
                valor_sugerido=esperado,
                contexto=contexto,
            ))

    for email, filas in sorted(emails_globales.items()):
        unicas = sorted(set(filas))
        if len(unicas) > 1:
            hallazgos.append(_hallazgo(
                unicas[0], "correos_raw", "correo_duplicado_global", "info",
                f"Correo repetido en {len(unicas)} renglones: {', '.join(map(str, unicas))}.",
                valor_actual=email,
                valor_sugerido="Revisar si la repetición es intencional.",
            ))

    hallazgos.sort(key=lambda h: (
        h["fila_excel"] if h["fila_excel"] is not None else 99999,
        h["codigo"],
    ))

    por_codigo = dict(Counter(h["codigo"] for h in hallazgos))
    return {
        "metadatos": {
            "fuente": str(ruta_xlsx.resolve()),
            "fecha_auditoria": datetime.now().isoformat(timespec="seconds"),
            "total_hallazgos": len(hallazgos),
            "total_registros": len(df),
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
