"""Lectura de todas las pestañas del Excel V2 hacia filas internas V5."""
from __future__ import annotations

from pathlib import Path

import openpyxl
from unidecode import unidecode

from src.fge_reporte.organigrama.consolidado.estructura import extraer_correos, leer_filas
from src.fge_reporte.organigrama.consolidado_v5.limpieza import (
    limpiar_nombre_unidad,
    vaciar_si_conteo,
)


def _norm(texto) -> str:
    if not texto:
        return ""
    return unidecode(str(texto)).lower().strip()


def _celda(ws, fila: int, col: int):
    v = ws.cell(row=fila, column=col).value
    if v is None:
        return None
    s = str(v).strip()
    return s if s and s.lower() not in ("nan", "none") else None


def _recomputar_nivel(ur, ue, ui, uf) -> str:
    if uf:
        return "UF"
    if ui:
        return "UI"
    if ue:
        return "UE"
    return "UR"


def _fila_base(**kwargs) -> dict:
    row = {
        "unidad_responsable": None,
        "unidad_ejecutora": None,
        "unidad_informante": None,
        "unidad_final": None,
        "region": None,
        "nombre": None,
        "apellido_paterno": None,
        "apellido_materno": None,
        "nivel_renglon": "UR",
        "correos_v2": [],
        "origen": "",
    }
    row.update(kwargs)
    return row


def _buscar_ancla(filas_main: list[dict], fragmentos: list[str]) -> dict | None:
    frags = [_norm(f) for f in fragmentos if f]
    if not frags:
        return None
    for fila in filas_main:
        blob = " ".join(
            _norm(fila.get(k))
            for k in ("unidad_responsable", "unidad_ejecutora", "unidad_informante", "unidad_final")
        )
        if any(f in blob for f in frags):
            return fila
    return None


def filas_desde_principal(ruta_xlsx: Path, origen: str) -> list[dict]:
    filas = []
    for reg in leer_filas(ruta_xlsx):
        ur = limpiar_nombre_unidad(reg.get("unidad_responsable"))
        ue = limpiar_nombre_unidad(vaciar_si_conteo(reg.get("unidad_ejecutora")))
        ui = limpiar_nombre_unidad(reg.get("unidad_informante"))
        uf = limpiar_nombre_unidad(reg.get("unidad_final"))
        region = limpiar_nombre_unidad(reg.get("region"))
        correos = list(reg.get("correos_detectados") or extraer_correos(
            " ".join(filter(None, [reg.get("correo"), reg.get("alias")]))
        ))
        filas.append(_fila_base(
            unidad_responsable=ur,
            unidad_ejecutora=ue,
            unidad_informante=ui,
            unidad_final=uf,
            region=region,
            nombre=reg.get("nombre"),
            apellido_paterno=reg.get("apellido_paterno"),
            apellido_materno=reg.get("apellido_materno"),
            nivel_renglon=_recomputar_nivel(ur, ue, ui, uf),
            correos_v2=correos,
            origen=origen,
        ))
    return filas


def _leer_grupo_col1_unidad_col2(
    ws,
    *,
    origen: str,
    filas_main: list[dict],
    ancla_frags: list[str],
    col_grupo: int = 1,
    col_unidad: int = 2,
    col_ap_pat: int = 3,
    col_ap_mat: int = 4,
    col_nombre: int = 5,
    col_correo: int = 6,
    col_region: int | None = None,
) -> list[dict]:
    ancla = _buscar_ancla(filas_main, ancla_frags)
    ur = ancla.get("unidad_responsable") if ancla else None
    ue_ancla = ancla.get("unidad_ejecutora") if ancla else None
    grupo = None
    out = []
    for r in range(2, ws.max_row + 1):
        nuevo_grupo = _celda(ws, r, col_grupo)
        if nuevo_grupo:
            grupo = limpiar_nombre_unidad(nuevo_grupo) or grupo
        unidad = limpiar_nombre_unidad(_celda(ws, r, col_unidad))
        correo_txt = _celda(ws, r, col_correo)
        correos = extraer_correos(correo_txt) if correo_txt else []
        nombre = _celda(ws, r, col_nombre)
        ap_pat = _celda(ws, r, col_ap_pat)
        ap_mat = _celda(ws, r, col_ap_mat)
        region = limpiar_nombre_unidad(_celda(ws, r, col_region)) if col_region else None

        if not unidad and not correos and not nombre:
            continue

        if not unidad:
            continue

        ue = ue_ancla or grupo
        ui = unidad
        if not ur:
            ur_row = grupo
            ue = unidad
            ui = None
        else:
            ur_row = ur

        out.append(_fila_base(
            unidad_responsable=ur_row,
            unidad_ejecutora=ue,
            unidad_informante=ui,
            unidad_final=None,
            region=region,
            nombre=nombre,
            apellido_paterno=ap_pat,
            apellido_materno=ap_mat,
            nivel_renglon=_recomputar_nivel(ur_row, ue, ui, None),
            correos_v2=correos,
            origen=origen,
        ))
    return out


def _leer_cjim_regionales(ws, filas_main: list[dict], origen: str) -> list[dict]:
    ancla = _buscar_ancla(filas_main, ["centro de justicia integral", "cjim"])
    ur = ancla.get("unidad_responsable") if ancla else "Vicefiscalía de Derechos Humanos"
    ue_canon = limpiar_nombre_unidad(
        (ancla or {}).get("unidad_ejecutora") or "Centro de Justicia Integral para las Mujeres (CJIM)"
    )
    region = None
    ue = ue_canon
    out = []
    for r in range(2, ws.max_row + 1):
        nueva_region = limpiar_nombre_unidad(_celda(ws, r, 1))
        if nueva_region:
            region = nueva_region
        nuevo_ue = limpiar_nombre_unidad(_celda(ws, r, 2))
        if nuevo_ue:
            ue = nuevo_ue
        ui = limpiar_nombre_unidad(_celda(ws, r, 3))
        correo_txt = _celda(ws, r, 7)
        correos = extraer_correos(correo_txt) if correo_txt else []
        nombre = _celda(ws, r, 6)
        ap_pat = _celda(ws, r, 4)
        ap_mat = _celda(ws, r, 5)

        if not ui and not nuevo_ue and not correos and not nombre:
            continue

        out.append(_fila_base(
            unidad_responsable=ur,
            unidad_ejecutora=ue or ue_canon,
            unidad_informante=ui,
            unidad_final=None,
            region=region,
            nombre=nombre,
            apellido_paterno=ap_pat,
            apellido_materno=ap_mat,
            nivel_renglon=_recomputar_nivel(ur, ue or ue_canon, ui, None),
            correos_v2=correos,
            origen=origen,
        ))
    return out


def leer_todas_pestanias(ruta_xlsx: Path) -> list[dict]:
    origen_main = "V2 principal"
    filas = filas_desde_principal(ruta_xlsx, origen_main)

    wb = openpyxl.load_workbook(ruta_xlsx, data_only=True)
    try:
        for name in wb.sheetnames:
            n = _norm(name)
            ws = wb[name]
            if n.startswith("id ur") or "id_pat" in n.replace(" ", ""):
                continue
            if "cjim" in n:
                filas.extend(_leer_cjim_regionales(ws, filas, f"V2 {name}"))
            elif "enlace" in n:
                filas.extend(_leer_grupo_col1_unidad_col2(
                    ws,
                    origen=f"V2 {name}",
                    filas_main=filas,
                    ancla_frags=["agencia de invest", "enlace administrativo", "inteligencia e invest"],
                ))
            elif "policia" in n or "investigac" in n:
                filas.extend(_leer_grupo_col1_unidad_col2(
                    ws,
                    origen=f"V2 {name}",
                    filas_main=filas,
                    ancla_frags=["coordinacion de policia de investigacion", "coordinación de policía"],
                ))
    finally:
        wb.close()
    return filas
