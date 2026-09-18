"""Personas con más de un correo: GW (nombre/CURP) ∪ titular v5."""
from __future__ import annotations

import pandas as pd

from src.fge_reporte.common.text import normalizar_nombre
from src.fge_reporte.organigrama.email_classifier import (
    clasificar_correo,
    construir_indice_nominales_gw,
    tokens_unidad_organigrama,
)
from src.fge_reporte.organigrama.email_parser import parsear_correos_celda

COLS_MULTIPLES = [
    "persona",
    "email",
    "clasificacion",
    "gw_status",
    "en_gw",
    "en_catalogo_v5",
    "unidades_v5",
    "ids_organigrama_v5",
    "origen_vinculo",
    "correos_persona",
    "cantidad",
    "nombre_incompleto",
    "posible_homonimo",
    "ausente_gw",
    "titular_varios_renglones_v5",
]

_PARTICULAS = frozenset({"DE", "DEL", "LA", "LAS", "LOS", "Y"})
_ORIGEN_ORDEN = ("gw_nombre", "curp", "v5_titular")
_CLASIF_ORDEN = {"nominal": 0, "area": 1, "dudoso": 2}


def _texto(valor) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return ""
    texto = str(valor).strip()
    return "" if texto.lower() in ("nan", "none") else texto


def _curp_valido(valor) -> bool:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return False
    s = str(valor).strip().upper()
    return len(s) == 18 and s.isalnum()


def _email_norm(valor) -> str:
    return _texto(valor).lower()


def _tokens_significativos(nombre_norm: str) -> list[str]:
    return [t for t in nombre_norm.split() if t and t not in _PARTICULAS]


def nombre_incompleto(nombre_norm: str) -> bool:
    return bool(nombre_norm) and len(_tokens_significativos(nombre_norm)) < 3


def _titular_norm(row: pd.Series) -> str:
    nombre = _texto(row.get("nombre"))
    paterno = _texto(row.get("apellido_paterno"))
    materno = _texto(row.get("apellido_materno"))
    if not nombre and not paterno and not materno:
        return ""
    return normalizar_nombre(f"{nombre} {paterno} {materno}")


def _titular_display(row: pd.Series) -> str:
    partes = [
        _texto(row.get("nombre")),
        _texto(row.get("apellido_paterno")),
        _texto(row.get("apellido_materno")),
    ]
    return " ".join(p for p in partes if p)


def _curp_fila(row: pd.Series) -> str:
    for clave in ("curp", "curp_rrhh"):
        val = _texto(row.get(clave)).upper()
        if _curp_valido(val):
            return val
    return ""


class _UF:
    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def add(self, x: str) -> None:
        if x not in self.parent:
            self.parent[x] = x

    def find(self, x: str) -> str:
        self.add(x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: str, b: str) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra

    def union_all(self, items: list[str]) -> None:
        if not items:
            return
        cabeza = items[0]
        self.add(cabeza)
        for item in items[1:]:
            self.union(cabeza, item)


def _meta_vacio(email: str) -> dict:
    return {
        "email": email,
        "en_gw": False,
        "clasificacion": None,
        "gw_status": None,
        "tipo_nombre_gw": None,
        "nombre_completo_gw": "",
        "nombre_norm_gw": "",
        "curp": "",
        "org_unit_path": "",
        "adscripcion": "",
        "en_catalogo_v5": False,
        "unidades_v5": [],
        "ids_organigrama_v5": [],
        "origen": set(),
        "titular_display": "",
    }


def _asegurar(meta: dict[str, dict], email: str) -> dict:
    if email not in meta:
        meta[email] = _meta_vacio(email)
    return meta[email]


def _agregar_lista(destino: list[str], valor: str) -> None:
    if valor and valor not in destino:
        destino.append(valor)


def _mejor_nombre(candidatos: list[str]) -> str:
    vivos = [c for c in candidatos if c]
    if not vivos:
        return ""

    def clave(n: str) -> tuple:
        norm = normalizar_nombre(n)
        return (len(_tokens_significativos(norm)), len(norm), n)

    return max(vivos, key=clave)


def _origen_texto(origenes: set[str]) -> str:
    return ", ".join(o for o in _ORIGEN_ORDEN if o in origenes)


def agrupar_multiples_correos(
    df_inventario: pd.DataFrame,
    df_unidades: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Clusters de persona con ≥ 2 correos distintos. Sin fuzzy."""
    uf = _UF()
    meta: dict[str, dict] = {}
    name_buckets: dict[str, list[str]] = {}
    curp_buckets: dict[str, list[str]] = {}
    titular_buckets: dict[str, list[str]] = {}
    titular_renglones: dict[str, set] = {}
    titular_display: dict[str, str] = {}

    df_inv = df_inventario if df_inventario is not None else pd.DataFrame()
    indice = construir_indice_nominales_gw(df_inv) if not df_inv.empty else {}
    tokens = tokens_unidad_organigrama(df_unidades) if df_unidades is not None else set()

    if not df_inv.empty:
        for _, row in df_inv.iterrows():
            email = _email_norm(row.get("email"))
            if not email or "@" not in email:
                continue
            m = _asegurar(meta, email)
            m["en_gw"] = True
            m["clasificacion"] = row.get("clasificacion")
            m["gw_status"] = _texto(row.get("gw_status")) or None
            m["tipo_nombre_gw"] = _texto(row.get("tipo_nombre_gw")) or None
            m["nombre_completo_gw"] = _texto(row.get("nombre_completo_gw")) or " ".join(
                p for p in (_texto(row.get("first_name")), _texto(row.get("last_name"))) if p
            )
            m["nombre_norm_gw"] = _texto(row.get("nombre_norm_gw")) or normalizar_nombre(
                m["nombre_completo_gw"]
            )
            m["curp"] = _curp_fila(row)
            m["org_unit_path"] = _texto(row.get("org_unit_path"))
            m["adscripcion"] = _texto(row.get("adscripcion")) or _texto(
                row.get("adscripcion_estructura")
            )
            m["en_catalogo_v5"] = bool(row.get("en_catalogo_v5"))
            for unidad in _texto(row.get("unidades_v5")).split(";"):
                _agregar_lista(m["unidades_v5"], unidad.strip())
            for oid in _texto(row.get("ids_organigrama_v5")).split(";"):
                _agregar_lista(m["ids_organigrama_v5"], oid.strip())

            if m["tipo_nombre_gw"] == "persona" and m["nombre_norm_gw"]:
                name_buckets.setdefault(m["nombre_norm_gw"], []).append(email)
                m["origen"].add("gw_nombre")
            if m["curp"]:
                curp_buckets.setdefault(m["curp"], []).append(email)

    if df_unidades is not None and not df_unidades.empty:
        for _, row in df_unidades.iterrows():
            tnorm = _titular_norm(row)
            if not tnorm:
                continue
            correos = parsear_correos_celda(row.get("correos_raw"))
            if not correos:
                continue
            titular_renglones.setdefault(tnorm, set()).add(row.get("id_renglon"))
            titular_display.setdefault(tnorm, _titular_display(row))
            for email in correos:
                titular_buckets.setdefault(tnorm, []).append(email)
                m = _asegurar(meta, email)
                m["origen"].add("v5_titular")
                m["en_catalogo_v5"] = True
                if not m["titular_display"]:
                    m["titular_display"] = titular_display[tnorm]
                unidad = _texto(row.get("unidad_efectiva")) or _texto(row.get("unidad_responsable"))
                _agregar_lista(m["unidades_v5"], unidad)
                _agregar_lista(m["ids_organigrama_v5"], _texto(row.get("id_organigrama")))
                if not m["en_gw"] and m["clasificacion"] is None:
                    local = email.split("@")[0]
                    clasif, _, _ = clasificar_correo(local, indice, tokens)
                    m["clasificacion"] = clasif

    for bucket in name_buckets.values():
        uf.union_all(bucket)
    for curp, bucket in curp_buckets.items():
        uf.union_all(bucket)
        if len(set(bucket)) >= 2:
            for email in bucket:
                meta[email]["origen"].add("curp")
    for bucket in titular_buckets.values():
        uf.union_all(bucket)

    for nombre, gw_emails in name_buckets.items():
        v5_emails = titular_buckets.get(nombre)
        if gw_emails and v5_emails:
            uf.union(gw_emails[0], v5_emails[0])

    grupos: dict[str, list[str]] = {}
    for email in uf.parent:
        grupos.setdefault(uf.find(email), []).append(email)

    registros: list[dict] = []
    for miembros in grupos.values():
        emails = sorted(set(miembros))
        if len(emails) < 2:
            continue

        candidatos = []
        curps: set[str] = set()
        ous: set[str] = set()
        ads: set[str] = set()
        titulares_en_grupo: set[str] = set()
        for email in emails:
            m = meta[email]
            if m["tipo_nombre_gw"] == "persona":
                candidatos.append(m["nombre_completo_gw"])
                if m["org_unit_path"]:
                    ous.add(m["org_unit_path"])
                if m["adscripcion"]:
                    ads.add(m["adscripcion"])
            if m["titular_display"]:
                candidatos.append(m["titular_display"])
            if m["curp"]:
                curps.add(m["curp"])
            if m["nombre_norm_gw"] and m["tipo_nombre_gw"] == "persona":
                if m["nombre_norm_gw"] in titular_renglones:
                    titulares_en_grupo.add(m["nombre_norm_gw"])
            tnorm = normalizar_nombre(m["titular_display"]) if m["titular_display"] else ""
            if tnorm:
                titulares_en_grupo.add(tnorm)

        persona = _mejor_nombre(candidatos)
        persona_norm = normalizar_nombre(persona)
        incompleto = nombre_incompleto(persona_norm)
        homonimo = len(curps) > 1 or (
            incompleto and (len(ous) > 1 or len(ads) > 1)
        )
        varios_renglones = any(len(titular_renglones.get(t, set())) > 1 for t in titulares_en_grupo)
        lista_correos = ", ".join(emails)
        cantidad = len(emails)

        for email in emails:
            m = meta[email]
            registros.append({
                "persona": persona,
                "email": email,
                "clasificacion": m["clasificacion"] or "dudoso",
                "gw_status": m["gw_status"],
                "en_gw": m["en_gw"],
                "en_catalogo_v5": m["en_catalogo_v5"],
                "unidades_v5": "; ".join(m["unidades_v5"]) if m["unidades_v5"] else None,
                "ids_organigrama_v5": "; ".join(m["ids_organigrama_v5"]) if m["ids_organigrama_v5"] else None,
                "origen_vinculo": _origen_texto(m["origen"]),
                "correos_persona": lista_correos,
                "cantidad": cantidad,
                "nombre_incompleto": incompleto,
                "posible_homonimo": homonimo,
                "ausente_gw": not m["en_gw"],
                "titular_varios_renglones_v5": varios_renglones,
            })

    if not registros:
        return pd.DataFrame(columns=COLS_MULTIPLES)

    out = pd.DataFrame(registros)
    out["_ord_clasif"] = out["clasificacion"].map(lambda c: _CLASIF_ORDEN.get(c, 9))
    out = out.sort_values(
        ["persona", "_ord_clasif", "email"],
        kind="mergesort",
    ).drop(columns="_ord_clasif")
    return out.reset_index(drop=True)[COLS_MULTIPLES]
