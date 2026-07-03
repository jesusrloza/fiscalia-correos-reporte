"""Extracción de la estructura organizacional FGE desde Excel a JSON."""
import json
import re
from datetime import date, datetime
from pathlib import Path

import openpyxl

HOJA_ESTRUCTURA = "ID UR_UE_UI_FGE 2026(id_PAT)"

_DOMAIN_TYPOS = {
    "@fiscaliamichoacan.go.mx": "@fiscaliamichoacan.gob.mx",
    "@comsoc.fiscaliamichoacan.go.mx": "@comsoc.fiscaliamichoacan.gob.mx",
}

COLS = {
    "id_ur": 1,
    "unidad_responsable": 2,
    "id_ue": 3,
    "unidad_ejecutora": 4,
    "id_ui": 5,
    "unidad_informante": 6,
    "id_uf": 7,
    "unidad_final": 8,
    "region": 9,
    "apellido_paterno": 10,
    "apellido_materno": 11,
    "nombre": 12,
    "correo": 13,
    "alias": 14,
    "responsable": 15,
    "estatus": 16,
    "directorio_publico": 17,
    "fecha_asignacion": 18,
    "modo_asignacion": 19,
    "ultimo_acceso": 20,
}

RE_CORREO = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def normalizar_email_institucional(email: str) -> str:
    """Normaliza un correo institucional: minúsculas y corrección de typos de dominio."""
    if not email or "@" not in str(email):
        return ""
    texto = str(email).strip().lower()
    for typo, canonico in _DOMAIN_TYPOS.items():
        if texto.endswith(typo):
            return texto[: -len(typo)] + canonico
    return texto


def limpiar(valor):
    if valor is None:
        return None
    if isinstance(valor, (datetime, date)):
        return valor.date().isoformat() if isinstance(valor, datetime) else valor.isoformat()
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    texto = str(valor).strip()
    return texto if texto else None


def extraer_correos(texto) -> list[str]:
    if not texto:
        return []
    encontrados = [normalizar_email_institucional(c) for c in RE_CORREO.findall(str(texto))]
    vistos, unicos = set(), []
    for c in encontrados:
        if c and c not in vistos:
            vistos.add(c)
            unicos.append(c)
    return unicos


def _es_fila_resumen(fila: dict) -> bool:
    """Filas agregadas del Excel (totales de unidades), no unidades reales.

    Se detecta por texto de totales, no por el número (12, 59, etc.), para que
    siga funcionando si cambia la cantidad de UR/UE.
    """
    textos = " ".join(
        str(fila.get(k) or "")
        for k in (
            "id_unidad_responsable",
            "unidad_responsable",
            "id_unidad_ejecutora",
            "unidad_ejecutora",
            "unidad_informante",
            "unidad_final",
        )
    ).upper()
    if "UNIDADES RESPONSABLES" in textos or "UNIDADES EJECUTORAS" in textos:
        return True
    # Formato corto histórico: "12 UNIDADES" en id o nombre
    return bool(re.search(r"\b\d+\s+UNIDADES\b", textos))


def _valor_unidad(valor) -> bool:
    if not valor:
        return False
    s = str(valor).strip()
    return bool(s) and s.lower() not in ("nan", "none") and not s.isdigit()


def _asignar_nivel_renglon(nuevo_ur, nuevo_ue, nuevo_ui, nuevo_uf, ur, ue, ui, uf) -> str:
    if nuevo_uf:
        return "UF"
    if nuevo_ui:
        return "UI"
    if nuevo_ue:
        return "UE"
    if nuevo_ur:
        return "UR"
    if _valor_unidad(uf):
        return "UF"
    if _valor_unidad(ui):
        return "UI"
    if _valor_unidad(ue):
        return "UE"
    return "UR"


def leer_filas(ruta: Path) -> list[dict]:
    wb = openpyxl.load_workbook(ruta, data_only=True)
    if HOJA_ESTRUCTURA in wb.sheetnames:
        ws = wb[HOJA_ESTRUCTURA]
    else:
        ws = wb.worksheets[0]

    def celda(fila, clave):
        return limpiar(ws.cell(row=fila, column=COLS[clave]).value)

    filas = []
    ur = ue = ui = uf = None
    ur_id = ue_id = ui_id = uf_id = None

    for r in range(2, ws.max_row + 1):
        nuevo_ur = celda(r, "unidad_responsable")
        nuevo_ue = celda(r, "unidad_ejecutora")
        nuevo_ui = celda(r, "unidad_informante")
        nuevo_uf = celda(r, "unidad_final")

        if nuevo_ur:
            ur, ur_id = nuevo_ur, celda(r, "id_ur")
            ue = ui = uf = None
            ue_id = ui_id = uf_id = None
        if nuevo_ue:
            ue, ue_id = nuevo_ue, celda(r, "id_ue")
            ui = uf = None
            ui_id = uf_id = None
        if nuevo_ui:
            ui, ui_id = nuevo_ui, celda(r, "id_ui")
            uf = None
            uf_id = None
        if nuevo_uf:
            uf, uf_id = nuevo_uf, celda(r, "id_uf")

        correo = celda(r, "correo")
        alias = celda(r, "alias")
        nombre = celda(r, "nombre")
        ap_pat = celda(r, "apellido_paterno")
        ap_mat = celda(r, "apellido_materno")

        region = celda(r, "region")
        responsable = celda(r, "responsable")
        estatus = celda(r, "estatus")

        if not any([
            nuevo_ur, nuevo_ue, nuevo_ui, nuevo_uf,
            correo, alias, nombre, ap_pat, ap_mat, region, responsable, estatus,
        ]):
            continue

        filas.append({
            "fila_excel": r,
            "nivel_renglon": _asignar_nivel_renglon(nuevo_ur, nuevo_ue, nuevo_ui, nuevo_uf, ur, ue, ui, uf),
            "id_unidad_responsable": ur_id,
            "unidad_responsable": ur,
            "id_unidad_ejecutora": ue_id,
            "unidad_ejecutora": ue,
            "id_unidad_informante": ui_id,
            "unidad_informante": ui,
            "id_unidad_final": uf_id,
            "unidad_final": uf,
            "region": region,
            "nombre": nombre,
            "apellido_paterno": ap_pat,
            "apellido_materno": ap_mat,
            "correo": correo,
            "alias": alias,
            "correos_detectados": extraer_correos(" ".join(filter(None, [correo, alias]))),
            "responsable": responsable,
            "estatus": estatus,
            "directorio_publico": celda(r, "directorio_publico"),
            "fecha_asignacion": celda(r, "fecha_asignacion"),
            "modo_asignacion": celda(r, "modo_asignacion"),
            "ultimo_acceso": celda(r, "ultimo_acceso"),
        })

    return [f for f in filas if not _es_fila_resumen(f)]


def contacto_de(fila: dict) -> dict:
    return {
        "nombre": fila["nombre"],
        "apellido_paterno": fila["apellido_paterno"],
        "apellido_materno": fila["apellido_materno"],
        "region": fila["region"],
        "correo": fila["correo"],
        "alias": fila["alias"],
        "correos_detectados": fila["correos_detectados"],
        "responsable": fila["responsable"],
        "estatus": fila["estatus"],
    }


def construir_arbol(filas: list[dict]) -> list[dict]:
    arbol = []
    idx_ur, idx_ue, idx_ui = {}, {}, {}

    for f in filas:
        ur = f["unidad_responsable"]
        if not ur:
            continue

        if ur not in idx_ur:
            nodo_ur = {
                "id": f["id_unidad_responsable"],
                "nombre": ur,
                "contacto": None,
                "unidades_ejecutoras": [],
            }
            idx_ur[ur] = nodo_ur
            arbol.append(nodo_ur)
        nodo_ur = idx_ur[ur]

        ue = f["unidad_ejecutora"]
        if not ue:
            if nodo_ur["contacto"] is None:
                nodo_ur["contacto"] = contacto_de(f)
            continue

        clave_ue = (ur, ue)
        if clave_ue not in idx_ue:
            nodo_ue = {
                "id": f["id_unidad_ejecutora"],
                "nombre": ue,
                "contacto": None,
                "unidades_informantes": [],
            }
            idx_ue[clave_ue] = nodo_ue
            nodo_ur["unidades_ejecutoras"].append(nodo_ue)
        nodo_ue = idx_ue[clave_ue]

        ui = f["unidad_informante"]
        if not ui:
            if nodo_ue["contacto"] is None:
                nodo_ue["contacto"] = contacto_de(f)
            continue

        clave_ui = (ur, ue, ui)
        if clave_ui not in idx_ui:
            nodo_ui = {
                "id": f["id_unidad_informante"],
                "nombre": ui,
                "contacto": None,
                "unidades_finales": [],
            }
            idx_ui[clave_ui] = nodo_ui
            nodo_ue["unidades_informantes"].append(nodo_ui)
        nodo_ui = idx_ui[clave_ui]

        uf = f["unidad_final"]
        if not uf:
            if nodo_ui["contacto"] is None:
                nodo_ui["contacto"] = contacto_de(f)
            continue

        nodo_ui["unidades_finales"].append({
            "id": f["id_unidad_final"],
            "nombre": uf,
            "contacto": contacto_de(f),
        })

    return arbol


def extraer_estructura_json(ruta_entrada: Path, ruta_salida: Path) -> dict:
    filas = leer_filas(ruta_entrada)
    arbol = construir_arbol(filas)
    documento = {
        "metadatos": {
            "fuente": str(ruta_entrada),
            "fecha_extraccion": datetime.now().isoformat(timespec="seconds"),
            "total_registros": len(filas),
            "total_unidades_responsables": len(arbol),
            "descripcion": (
                "Estructura organizacional de la Fiscalía General del Estado "
                "de Michoacán (FGE) con jerarquía Unidad Responsable → "
                "Ejecutora → Informante → Final."
            ),
        },
        "estructura": arbol,
        "registros_planos": filas,
    }
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta_salida, "w", encoding="utf-8") as fh:
        json.dump(documento, fh, ensure_ascii=False, indent=2)
    return documento


def cargar_estructura_json(ruta: Path) -> dict:
    with open(ruta, encoding="utf-8") as fh:
        datos = json.load(fh)
    if "registros_planos" not in datos:
        raise ValueError("La estructura no contiene 'registros_planos'.")
    return datos
