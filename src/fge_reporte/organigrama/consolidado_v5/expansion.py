"""Expansión de unidades regionales desde Google Workspace."""
from __future__ import annotations

import json
from pathlib import Path

from unidecode import unidecode

from config import BASE_DIR
from src.fge_reporte.organigrama.consolidado.estructura import normalizar_email_institucional
from src.fge_reporte.organigrama.consolidado_v5.limpieza import limpiar_nombre_unidad
from src.fge_reporte.organigrama.email_classifier import clasificar_correo, construir_indice_nominales_gw

_CONFIG_CACHE: dict | None = None


def cargar_unidades_regionales(ruta: Path | None = None) -> dict:
    global _CONFIG_CACHE
    if _CONFIG_CACHE is None:
        path = ruta or (BASE_DIR / "config" / "dominio" / "unidades_regionales.json")
        with open(path, encoding="utf-8") as fh:
            _CONFIG_CACHE = json.load(fh)
    return _CONFIG_CACHE


def recargar_config() -> None:
    global _CONFIG_CACHE
    _CONFIG_CACHE = None


def _norm(texto) -> str:
    if not texto:
        return ""
    return unidecode(str(texto)).lower().strip()


def _aliases_region_ordenados(cfg: dict) -> list[tuple[str, str]]:
    pares = []
    for reg in cfg["regiones"]:
        for alias in sorted(reg["aliases"], key=len, reverse=True):
            pares.append((alias.lower(), reg["nombre"]))
    pares.sort(key=lambda x: len(x[0]), reverse=True)
    return pares


def region_desde_local(local: str, cfg: dict | None = None) -> str | None:
    cfg = cfg or cargar_unidades_regionales()
    loc = _norm(local)
    for alias, nombre in _aliases_region_ordenados(cfg):
        if loc == alias or loc.endswith("." + alias) or loc.startswith(alias + "."):
            return nombre
        if loc.startswith("cjim") and loc[4:] == alias:
            return nombre
        compact = loc.replace(".", "")
        if compact == "cjim" + alias or compact.endswith(alias) and compact.startswith("cjim"):
            if compact == "cjim" + alias:
                return nombre
    return None


def canonicalizar_region(texto, cfg: dict | None = None) -> str | None:
    """Mapea alias o nombre sucio a la etiqueta canónica del catálogo."""
    if not texto:
        return None
    cfg = cfg or cargar_unidades_regionales()
    n = _norm(texto).replace(" ", "")
    for reg in cfg["regiones"]:
        if _norm(reg["nombre"]).replace(" ", "") == n:
            return reg["nombre"]
        if any(_norm(a).replace(" ", "") == n for a in reg["aliases"]):
            return reg["nombre"]
    return limpiar_nombre_unidad(texto)


def _emails_fila(fila: dict) -> set[str]:
    emails = set()
    for clave in ("correos_verificados", "propuestas", "correos_v2"):
        for c in fila.get(clave) or []:
            n = normalizar_email_institucional(c)
            if n:
                emails.add(n)
    return emails


def _emails_cubiertos(filas: list[dict]) -> set[str]:
    cubiertos: set[str] = set()
    for f in filas:
        cubiertos |= _emails_fila(f)
    return cubiertos


def _es_area(local: str, indice_nominales: dict, tokens_unidad: set[str]) -> bool:
    clasif, _, _ = clasificar_correo(local, indice_nominales, tokens_unidad)
    return clasif == "area"


def _buscar_ancla(filas: list[dict], fragmentos: list[str]) -> dict | None:
    frags = [_norm(f) for f in fragmentos if f]
    for fila in filas:
        blob = " ".join(
            _norm(fila.get(k))
            for k in ("unidad_responsable", "unidad_ejecutora", "unidad_informante", "unidad_final")
        )
        if any(f in blob for f in frags):
            return fila
    return None


def _clonar_base(ancla: dict | None, **overrides) -> dict:
    row = {
        "unidad_responsable": (ancla or {}).get("unidad_responsable"),
        "unidad_ejecutora": (ancla or {}).get("unidad_ejecutora"),
        "unidad_informante": None,
        "unidad_final": None,
        "region": None,
        "nombre": None,
        "apellido_paterno": None,
        "apellido_materno": None,
        "nivel_renglon": "UE",
        "correos_v2": [],
        "correos_verificados": [],
        "propuestas": [],
        "origen": "inferido_GW",
    }
    if ancla:
        row["unidad_responsable"] = ancla.get("unidad_responsable")
        row["unidad_ejecutora"] = ancla.get("unidad_ejecutora")
    row.update(overrides)
    return row


def _plantilla_ui(local: str, familia: dict) -> str | None:
    loc = _norm(local)
    for p in familia.get("plantillas_ui") or []:
        if any(t in loc for t in p["tokens"]):
            return p["unidad_informante"]
    return None


def _nivel_de(ur, ue, ui, uf) -> str:
    if uf:
        return "UF"
    if ui:
        return "UI"
    if ue:
        return "UE"
    return "UR"


def _token_familia_en_local(local: str, tokens: list[str]) -> bool:
    loc = _norm(local)
    return any(t in loc for t in tokens)


def expandir_desde_gw(
    filas: list[dict],
    correos_gw: set[str],
    df_gw=None,
    cfg: dict | None = None,
) -> list[dict]:
    """Agrega filas para correos de área en GW no cubiertos por V2 (familias + stems regionales)."""
    cfg = cfg or cargar_unidades_regionales()
    cubiertos = _emails_cubiertos(filas)
    indice = {}
    if df_gw is not None and len(df_gw):
        indice = construir_indice_nominales_gw(df_gw)
    tokens_unidad: set[str] = set()
    for f in filas:
        for k in ("unidad_responsable", "unidad_ejecutora", "unidad_informante", "unidad_final"):
            n = _norm(f.get(k)).replace(" ", "")
            if len(n) >= 4:
                tokens_unidad.add(n)

    extras: list[dict] = []
    gw_norm = {normalizar_email_institucional(c) for c in correos_gw if c}

    def _emit(email: str, row: dict) -> None:
        nonlocal cubiertos
        if email in cubiertos:
            return
        row = dict(row)
        row["correos_verificados"] = [email]
        row["propuestas"] = []
        row["correos_v2"] = []
        row["origen"] = "inferido_GW"
        row["nivel_renglon"] = _nivel_de(
            row.get("unidad_responsable"),
            row.get("unidad_ejecutora"),
            row.get("unidad_informante"),
            row.get("unidad_final"),
        )
        extras.append(row)
        cubiertos.add(email)

    # Familias (cjim, dpi, enlace)
    for familia in cfg.get("familias") or []:
        ancla = _buscar_ancla(filas, familia.get("ancla_ue_contains") or [])
        tokens = familia.get("tokens_local") or []
        for email in sorted(gw_norm):
            if email in cubiertos:
                continue
            local = email.split("@")[0]
            if not _token_familia_en_local(local, tokens):
                continue
            if not _es_area(local, indice, tokens_unidad):
                continue
            region = region_desde_local(local, cfg)
            ui = _plantilla_ui(local, familia)
            uf = None
            if local.startswith("subd.") and ui:
                uf = "Subdirección"
            row = _clonar_base(
                ancla,
                unidad_informante=ui,
                unidad_final=uf,
                region=region,
            )
            if familia["id"] == "dpi" and not ui:
                row["unidad_informante"] = "Dirección de Policía de Investigación"
            _emit(email, row)

    # Stems {oficina}.{region}
    stems = sorted(
        (o["local_stem"] for o in cfg.get("oficinas_replicables") or []),
        key=len,
        reverse=True,
    )
    aliases = _aliases_region_ordenados(cfg)
    for email in sorted(gw_norm):
        if email in cubiertos:
            continue
        local = email.split("@")[0]
        if not _es_area(local, indice, tokens_unidad):
            continue
        stem = None
        region = None
        for s in stems:
            for alias, nombre in aliases:
                if local == f"{s}.{alias}":
                    stem, region = s, nombre
                    break
            if stem:
                break
        if not stem:
            continue
        plantilla = None
        for fila in filas:
            for e in _emails_fila(fila):
                loc_e = e.split("@")[0]
                if loc_e == stem or loc_e.startswith(stem + "."):
                    plantilla = fila
                    break
            if plantilla:
                break
        if plantilla is None:
            for fila in filas:
                blob = " ".join(
                    _norm(fila.get(k))
                    for k in ("unidad_informante", "unidad_ejecutora", "unidad_final")
                )
                if stem.replace(".", " ") in blob or stem in blob.replace(" ", ""):
                    plantilla = fila
                    break
        row = _clonar_base(plantilla, region=region)
        if plantilla:
            row["unidad_informante"] = plantilla.get("unidad_informante")
            row["unidad_ejecutora"] = plantilla.get("unidad_ejecutora")
            row["unidad_responsable"] = plantilla.get("unidad_responsable")
            row["unidad_final"] = plantilla.get("unidad_final")
        else:
            row["unidad_ejecutora"] = stem
            row["unidad_responsable"] = row.get("unidad_responsable")
        _emit(email, row)

    return extras
