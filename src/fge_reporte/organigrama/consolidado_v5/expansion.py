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


def _blob_fila(fila: dict, claves=None) -> str:
    claves = claves or (
        "unidad_responsable", "unidad_ejecutora", "unidad_informante", "unidad_final",
    )
    return " ".join(_norm(fila.get(k)) for k in claves)


def _es_excluida(fila: dict, cfg: dict) -> bool:
    ancla = cfg.get("ancla_territorial") or {}
    ur = _norm(fila.get("unidad_responsable"))
    ue = _norm(fila.get("unidad_ejecutora"))
    if any(x in ur for x in ancla.get("excluir_ur_contains") or []):
        return True
    if any(x in ue for x in ancla.get("excluir_ue_contains") or []):
        return True
    return False


def _coincide_region_en_texto(texto: str, region_nombre: str, cfg: dict) -> bool:
    blob = _norm(texto).replace(" ", "")
    if not blob or not region_nombre:
        return False
    if _norm(region_nombre).replace(" ", "") in blob:
        return True
    for reg in cfg.get("regiones") or []:
        if reg["nombre"] != region_nombre:
            continue
        for alias in reg.get("aliases") or []:
            a = _norm(alias).replace(" ", "")
            if len(a) >= 4 and a in blob:
                return True
    return False


def _ur_territorial(filas: list[dict], cfg: dict) -> str | None:
    ancla = cfg.get("ancla_territorial") or {}
    prefer = ancla.get("prefer_ur_contains") or []
    for fila in filas:
        if _es_excluida(fila, cfg):
            continue
        ur = _norm(fila.get("unidad_responsable"))
        if any(p in ur for p in prefer):
            return fila.get("unidad_responsable")
    for fila in filas:
        if _es_excluida(fila, cfg):
            continue
        if "fiscalia regional" in _norm(fila.get("unidad_ejecutora")):
            return fila.get("unidad_responsable")
    return None


def _buscar_fiscalia_regional(filas: list[dict], region: str, cfg: dict) -> dict | None:
    """UE Fiscalía Regional de {región}, descartando fiscalías especializadas."""
    if not region:
        return None
    ancla = cfg.get("ancla_territorial") or {}
    prefer_ue = ancla.get("prefer_ue_contains") or ["fiscalia regional"]
    candidatas = []
    for fila in filas:
        if _es_excluida(fila, cfg):
            continue
        ue = fila.get("unidad_ejecutora") or ""
        ur = fila.get("unidad_responsable") or ""
        if not any(p in _norm(ue) or p in _norm(ur) for p in prefer_ue):
            continue
        if not (
            _coincide_region_en_texto(ue, region, cfg)
            or _coincide_region_en_texto(ur, region, cfg)
        ):
            continue
        candidatas.append(fila)
    if not candidatas:
        return None
    for fila in candidatas:
        if not fila.get("unidad_informante") and not fila.get("unidad_final"):
            return fila
    return candidatas[0]


def _etiqueta_stem(stem: str, cfg: dict) -> str | None:
    for oficina in cfg.get("oficinas_replicables") or []:
        if oficina.get("local_stem") == stem:
            return oficina.get("unidad_informante")
    return None


def _ancla_territorial_region(
    filas: list[dict],
    region: str,
    cfg: dict,
    *,
    unidad_informante: str | None = None,
    unidad_final: str | None = None,
) -> dict:
    """UR territorial + UE fiscalía regional; no clona fiscalías especializadas."""
    regional = _buscar_fiscalia_regional(filas, region, cfg)
    ur = (regional or {}).get("unidad_responsable") or _ur_territorial(filas, cfg)
    ue = (regional or {}).get("unidad_ejecutora")
    if not ue and region:
        ue = f"Fiscalía Regional de {region}"
    return {
        "unidad_responsable": ur,
        "unidad_ejecutora": ue,
        "unidad_informante": unidad_informante,
        "unidad_final": unidad_final,
    }


def _buscar_ancla(filas: list[dict], fragmentos: list[str]) -> dict | None:
    frags = [_norm(f) for f in fragmentos if f]
    for fila in filas:
        blob = _blob_fila(fila)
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
        ancla_propia = _buscar_ancla(filas, familia.get("ancla_ue_contains") or [])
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
            usar_territorial = (
                familia.get("ancla") == "territorial_si_region" and region
            )
            if usar_territorial:
                if familia["id"] == "dpi" and not ui:
                    ui = "Dirección de Policía de Investigación"
                jer = _ancla_territorial_region(
                    filas, region, cfg, unidad_informante=ui, unidad_final=uf,
                )
                row = _clonar_base(None, region=region, **jer)
            else:
                row = _clonar_base(
                    ancla_propia,
                    unidad_informante=ui,
                    unidad_final=uf,
                    region=region,
                )
                if familia["id"] == "dpi" and not ui:
                    row["unidad_informante"] = "Dirección de Policía de Investigación"
            _emit(email, row)

    # Stems {oficina}.{region} → vicefiscalía territorial + fiscalía regional
    oficinas_por_stem = {
        o["local_stem"]: o for o in (cfg.get("oficinas_replicables") or [])
    }
    stems = sorted(oficinas_por_stem.keys(), key=len, reverse=True)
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
        oficina = oficinas_por_stem.get(stem) or {}
        etiqueta = oficina.get("unidad_informante") or _etiqueta_stem(stem, cfg)
        uf = etiqueta if oficina.get("nivel") == "UF" else None
        ui = None if uf else etiqueta
        jer = _ancla_territorial_region(
            filas, region, cfg, unidad_informante=ui, unidad_final=uf,
        )
        row = _clonar_base(None, region=region, **jer)
        _emit(email, row)

    return extras
