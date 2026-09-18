"""Clasificación de correos nominales vs. correos de área."""
import re

import pandas as pd
from unidecode import unidecode

from config import (
    ACRONIMOS_INSTITUCIONALES_AREA,
    ETIQUETAS_DISPLAY_AREA,
    EXCEPCIONES_CORREO_AREA,
    LOCALES_GEOGRAFICOS_AREA,
    PALABRAS_CLAVE_CORREO_AREA,
    SUFIJOS_ROL_NOMINAL,
)
from src.fge_reporte.common.text import normalizar_token

_PARTICULAS_APELLIDO = {"de", "del", "la", "las", "los", "y"}
_SUFIJOS_ROL_STRIP = {s.lstrip(".") for s in SUFIJOS_ROL_NOMINAL}


def _tokens_nombre(texto: str) -> list[str]:
    if not isinstance(texto, str):
        return []
    return [unidecode(t).lower() for t in texto.split() if t.strip()]


def _apellidos_compactos(tokens: list[str]) -> list[str]:
    """Junta partículas (de/la/del) con el apellido: de la o → delao."""
    out: list[str] = []
    buf: list[str] = []
    for t in tokens:
        if t in _PARTICULAS_APELLIDO:
            buf.append(t)
            continue
        if buf:
            out.append("".join(buf) + t)
            buf = []
        else:
            out.append(t)
    return out


def construir_variantes_nominales(first_name: str, last_name: str) -> set[str]:
    first = _tokens_nombre(first_name)
    last = _apellidos_compactos(_tokens_nombre(last_name))
    if not first or not last:
        return set()

    nombre = first[0]
    ap_paterno = last[0]
    ap_materno = last[1] if len(last) > 1 else ""
    variantes = set()

    if nombre and ap_paterno:
        variantes.add(f"{nombre[0]}{ap_paterno}")
        variantes.add(f"{nombre[0]}.{ap_paterno}")
        variantes.add(f"{nombre}.{ap_paterno}")
        if ap_materno:
            variantes.add(f"{nombre}.{ap_paterno}.{ap_materno[0]}")
            variantes.add(f"{nombre[0]}{ap_paterno}{ap_materno[0]}")
            variantes.add(f"{nombre[0]}.{ap_paterno}.{ap_materno[0]}")
        if len(nombre) > 1 and ap_paterno:
            variantes.add(f"{nombre[:2]}{ap_paterno}")

    for suf in SUFIJOS_ROL_NOMINAL:
        variantes.add(f"{nombre[0]}{ap_paterno}{suf}".replace("..", "."))
        variantes.add(f"{nombre[0]}.{ap_paterno}{suf}")
        variantes.add(f"{nombre}.{ap_paterno}{suf}")

    return {v.strip(".") for v in variantes if v and len(v) >= 3}


def construir_indice_nominales_gw(df_gw: pd.DataFrame) -> dict[str, str]:
    """Mapea variantes nominales esperadas (desde nombre) al email en GW."""
    indice: dict[str, str] = {}
    for _, row in df_gw.iterrows():
        for variante in construir_variantes_nominales(row.get("first_name", ""), row.get("last_name", "")):
            indice.setdefault(variante, row["email"])
    return indice


def tokens_unidad_organigrama(df_unidades: pd.DataFrame) -> set[str]:
    tokens = set()
    for col in ("unidad_efectiva", "unidad_responsable", "unidad_ejecutora", "unidad_informante", "unidad_final"):
        if col not in df_unidades.columns:
            continue
        for val in df_unidades[col].dropna().unique():
            norm = normalizar_token(str(val))
            if len(norm) >= 4:
                tokens.add(norm)
            for parte in re.split(r"[\s.()]+", unidecode(str(val)).lower()):
                if len(parte) >= 4:
                    tokens.add(parte)
    return tokens


def _tiene_palabra_area(local: str) -> bool:
    return any(p in local for p in PALABRAS_CLAVE_CORREO_AREA)


def _coincide_token_organigrama(local: str, tokens_unidad: set[str]) -> bool:
    norm = normalizar_token(local.replace(".", ""))
    for tok in tokens_unidad:
        if len(tok) < 4:
            continue
        if local == tok or norm == tok:
            return True
        if len(tok) >= 6 and (local.startswith(tok + ".") or local.endswith("." + tok)):
            return True
        for parte in local.split("."):
            if parte == tok:
                return True
    return False


def _prefijo_funcional_o_institucional(prefijo: str, tokens_unidad: set[str]) -> bool:
    if not prefijo:
        return False
    if _tiene_palabra_area(prefijo):
        return True
    if _coincide_token_organigrama(prefijo, tokens_unidad):
        return True
    for segmento in prefijo.split("."):
        if _tiene_palabra_area(segmento):
            return True
        if segmento in tokens_unidad:
            return True
    return False


def _sufijo_institucional(local: str) -> str | None:
    for suf in sorted(SUFIJOS_ROL_NOMINAL, key=len, reverse=True):
        s = suf.lstrip(".")
        if local.endswith("." + s) or local.endswith(s):
            if local.endswith("." + s):
                return "." + s
            if local.endswith(s) and "." in local:
                return s
    return None


def _parece_nombre_persona_simple(local: str) -> bool:
    """Un solo segmento alfabético que parece inicial+apellido (ej. aquiroga, cbarrera)."""
    if "." in local:
        return False
    return bool(re.fullmatch(r"[a-z]{4,12}", local))


def _acronimo_concatenado_con_geo(texto: str) -> bool:
    """True si el local compacto es acrónimo institucional + localidad (cjimmorelia)."""
    compacto = texto.replace(".", "").lower()
    if not compacto.isalpha():
        return False
    geos = {g.lower() for g in LOCALES_GEOGRAFICOS_AREA}
    acronimos = sorted(
        (a.lower() for a in ACRONIMOS_INSTITUCIONALES_AREA if len(a) >= 3),
        key=len,
        reverse=True,
    )
    for acr in acronimos:
        if compacto.startswith(acr):
            resto = compacto[len(acr):]
            if resto in geos:
                return True
    return False


def _es_acronimo_institucional(local: str) -> bool:
    acronimos = {s.lstrip(".") for s in SUFIJOS_ROL_NOMINAL} | ACRONIMOS_INSTITUCIONALES_AREA
    if local in acronimos:
        return True
    if _acronimo_concatenado_con_geo(local):
        return True
    partes = local.split(".")
    if partes and partes[0] in acronimos:
        return True
    if len(partes) >= 2 and all(p in acronimos for p in partes):
        return True
    return False


def _segmento_institucional(seg: str, tokens_unidad: set[str] | None = None) -> bool:
    if not seg:
        return False
    if _tiene_palabra_area(seg) or seg in ACRONIMOS_INSTITUCIONALES_AREA:
        return True
    if _acronimo_concatenado_con_geo(seg):
        return True
    if seg in LOCALES_GEOGRAFICOS_AREA or seg in _SUFIJOS_ROL_STRIP:
        return True
    if tokens_unidad and seg in tokens_unidad:
        return True
    return False


def _segmento_parece_apellido(seg: str, tokens_unidad: set[str] | None = None) -> bool:
    return bool(
        seg.isalpha()
        and 3 <= len(seg) <= 16
        and not _segmento_institucional(seg, tokens_unidad)
    )


def _longitud_prefijo_personal(partes: list[str], tokens_unidad: set[str] | None = None) -> int:
    """Cuántos segmentos iniciales forman el nombre de persona (0 si el primero es institucional)."""
    if not partes or not all(p.isalpha() for p in partes[:1]):
        return 0
    if _segmento_institucional(partes[0], tokens_unidad):
        return 0

    if len(partes[0]) == 1:
        if len(partes) >= 2 and _segmento_parece_apellido(partes[1], tokens_unidad):
            if len(partes) >= 3 and len(partes[2]) == 1 and partes[2].isalpha():
                return 3
            return 2
        return 0

    if not re.fullmatch(r"[a-z]{2,16}", partes[0]):
        return 0

    if len(partes) == 1:
        return 1 if 4 <= len(partes[0]) <= 12 else 0

    if _segmento_parece_apellido(partes[1], tokens_unidad):
        if len(partes) >= 3 and len(partes[2]) == 1 and partes[2].isalpha():
            return 3
        return 2

    # inicial+apellido compacto + etiquetas: rfuentes.policia.uecs
    if len(partes[0]) >= 4:
        return 1
    return 0


def _parece_etiqueta_persona_con_funcion(local: str, indice_nominales: dict[str, str]) -> bool:
    """Nombre personal + segmentos de rol/área/geo (jmontes.victimas, a.navarro.mp)."""
    partes = local.split(".")
    n = _longitud_prefijo_personal(partes)
    if n < 1 or n >= len(partes):
        return False
    prefijo = ".".join(partes[:n])
    if _tiene_palabra_area(prefijo) or partes[0] in ACRONIMOS_INSTITUCIONALES_AREA:
        return False
    if prefijo in indice_nominales or n >= 1:
        return True
    return False


def _parece_nominal_patron(local: str, tokens_unidad: set[str] | None = None) -> bool:
    partes = local.split(".")
    n = _longitud_prefijo_personal(partes, tokens_unidad)
    if n >= 1 and n == len(partes):
        return True
    if _tiene_palabra_area(local):
        return False
    if tokens_unidad and _coincide_token_organigrama(local, tokens_unidad):
        return False
    if len(partes) >= 2:
        if 2 <= len(partes) <= 3 and all(2 <= len(p) <= 12 and p.isalpha() for p in partes):
            return True
        return False
    if re.fullmatch(r"[a-z]{5,9}", local):
        return True
    return False


def _normalizar_local_part(valor) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return ""
    texto = str(valor).strip()
    return "" if texto.lower() == "nan" else texto


def _texto_display(valor) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return ""
    texto = str(valor).strip()
    return "" if texto.lower() in ("nan", "none") else texto


def _display_tiene_etiqueta(plano: str) -> bool:
    compacto = plano.replace(" ", "").replace("-", "")
    if any(e in plano or e in compacto for e in ETIQUETAS_DISPLAY_AREA):
        return True
    return False


def _display_tiene_senal_area(
    texto: str,
    tokens_unidad: set[str],
    *,
    incluir_locales: bool = True,
) -> bool:
    """True si el texto de GW parece etiqueta de unidad, no de persona."""
    raw = _texto_display(texto)
    if not raw:
        return False
    plano = unidecode(raw).lower().strip()
    compacto = plano.replace(" ", "").replace("-", "")
    if _tiene_palabra_area(plano) or _tiene_palabra_area(compacto):
        return True
    if _display_tiene_etiqueta(plano):
        return True
    if _es_acronimo_institucional(compacto):
        return True
    if incluir_locales and compacto in LOCALES_GEOGRAFICOS_AREA:
        return True
    if incluir_locales and (compacto in tokens_unidad or normalizar_token(plano) in tokens_unidad):
        return True
    for parte in re.split(r"[\s.\-/]+", plano):
        if not parte:
            continue
        if parte in ACRONIMOS_INSTITUCIONALES_AREA or parte in ETIQUETAS_DISPLAY_AREA:
            return True
        if incluir_locales and parte in LOCALES_GEOGRAFICOS_AREA:
            return True
        if incluir_locales and parte in tokens_unidad:
            return True
        if incluir_locales and _coincide_token_organigrama(parte, tokens_unidad):
            return True
    return False


def _display_tecnico(texto: str) -> bool:
    raw = _texto_display(texto)
    if not raw:
        return False
    if raw.count("-") >= 2 or raw.count("_") >= 1:
        return True
    plano = unidecode(raw).lower()
    if "-" in raw and any(t in plano for t in ("cloud", "sec", "admin", "service", "av")):
        return True
    return False


def clasificar_display_name(
    first_name: str,
    last_name: str,
    tokens_unidad: set[str] | None = None,
) -> str:
    """Clasifica el display name de GW: persona, area o ambiguo.

    Se mira nombre y apellidos. Un First Name de pila sigue siendo persona
    aunque el apellido sea topónimo (María Zamora). Etiquetas institucionales
    en apellidos (FGE, en Línea, Service Admin) marcan área.
    """
    tokens_unidad = tokens_unidad or set()
    first = _texto_display(first_name)
    last = _texto_display(last_name)
    if not first and not last:
        return "ambiguo"
    if _display_tecnico(first) or _display_tecnico(last):
        return "area"
    if _display_tiene_senal_area(first, tokens_unidad, incluir_locales=True):
        return "area"
    if first:
        if _display_tiene_senal_area(last, tokens_unidad, incluir_locales=False):
            return "area"
        return "persona"
    if _display_tiene_senal_area(last, tokens_unidad, incluir_locales=True):
        return "area"
    return "ambiguo"


def clasificar_correo(
    local: str,
    indice_nominales: dict[str, str],
    tokens_unidad: set[str],
) -> tuple[str, str, str]:
    """Retorna (clasificacion, confianza, regla)."""
    local = _normalizar_local_part(local)
    if not local:
        return "dudoso", "baja", "sin_local_part"

    if local in EXCEPCIONES_CORREO_AREA:
        return "area", "alta", "excepcion_manual_validada"

    if (local.startswith("sub.") or local.startswith("dir.")) and len(local.split(".")) >= 2:
        return "area", "alta", "puesto_generico_institucional"

    partes = local.split(".")
    n_prefijo = _longitud_prefijo_personal(partes, tokens_unidad)
    if n_prefijo >= 1:
        prefijo = ".".join(partes[:n_prefijo])
        if prefijo in indice_nominales or local in indice_nominales:
            return "nominal", "alta", "coincide_variante_gw"
        if n_prefijo < len(partes):
            return "nominal", "media", "persona_con_etiqueta_funcional"
        if n_prefijo >= 2:
            return "nominal", "media", "patron_nombre_apellido"
        # Token único 4–12: no asumir nominal salvo índice GW (cbarrera, mzamora).

    if _parece_etiqueta_persona_con_funcion(local, indice_nominales):
        return "nominal", "media", "persona_con_etiqueta_funcional"

    if _tiene_palabra_area(local):
        if len(local.split(".")) >= 2 or len(local) >= 10:
            return "area", "alta", "palabra_clave_institucional"

    if local in indice_nominales:
        return "nominal", "alta", "coincide_variante_gw"

    if local in LOCALES_GEOGRAFICOS_AREA:
        return "area", "alta", "correo_regional"

    if _es_acronimo_institucional(local):
        return "area", "alta", "acronimo_institucional"

    if _coincide_token_organigrama(local, tokens_unidad):
        return "area", "media", "similitud_unidad_organigrama"

    sufijo = _sufijo_institucional(local)
    if sufijo:
        prefijo = local[: -len(sufijo)].rstrip(".")
        if _prefijo_funcional_o_institucional(prefijo, tokens_unidad):
            return "area", "alta", "sufijo_institucional_prefijo_funcional"
        if len(prefijo) <= 4 and prefijo.isalpha():
            return "area", "media", "combinacion_acronimos_institucional"
        if _parece_nombre_persona_simple(prefijo):
            return "nominal", "media", "patron_nombre_con_sufijo_rol"

    if _parece_nominal_patron(local, tokens_unidad):
        if any(local.endswith(s.lstrip(".")) for s in SUFIJOS_ROL_NOMINAL):
            return "nominal", "media", "patron_nombre_con_sufijo_rol"
        if len(local.split(".")) >= 2:
            return "nominal", "media", "patron_nombre_apellido"
        return "nominal", "media", "patron_inicial_apellido"

    if _tiene_palabra_area(local):
        return "area", "media", "palabra_clave_institucional"

    if len(local) >= 8 and "." not in local and not _parece_nominal_patron(local, tokens_unidad):
        return "area", "baja", "local_largo_sin_patron_nominal"

    if len(local) >= 10 and "." in local:
        return "area", "baja", "local_largo_segmentado"

    return "dudoso", "baja", "sin_regla_clara"


def clasificar_correos(
    df_correos: pd.DataFrame,
    df_gw: pd.DataFrame,
    df_unidades: pd.DataFrame,
) -> pd.DataFrame:
    indice = construir_indice_nominales_gw(df_gw)
    tokens = tokens_unidad_organigrama(df_unidades)

    df = df_correos.copy()
    clasificaciones, confianzas, reglas = [], [], []
    for _, row in df.iterrows():
        local = _normalizar_local_part(row.get("local_part"))
        c, conf, regla = clasificar_correo(local, indice, tokens)
        clasificaciones.append(c)
        confianzas.append(conf)
        reglas.append(regla)
    df["clasificacion"] = clasificaciones
    df["confianza"] = confianzas
    df["regla"] = reglas
    return df


def agregar_por_unidad(df_correos_clas: pd.DataFrame) -> pd.DataFrame:
    registros = []
    for id_renglon, grupo in df_correos_clas.groupby("id_renglon"):
        base = grupo.iloc[0]
        area = grupo[grupo["clasificacion"] == "area"]["email"].dropna().tolist()
        nominal = grupo[grupo["clasificacion"] == "nominal"]["email"].dropna().tolist()
        dudoso = grupo[grupo["clasificacion"] == "dudoso"]["email"].dropna().tolist()
        registros.append({
            "id_renglon": id_renglon,
            "unidad_responsable": base["unidad_responsable"],
            "unidad_ejecutora": base["unidad_ejecutora"],
            "unidad_informante": base["unidad_informante"],
            "unidad_efectiva": base["unidad_efectiva"],
            "nivel": base["nivel"],
            "nivel_renglon": base.get("nivel_renglon"),
            "correos_raw": base["correos_raw"],
            "correos_area": "; ".join(area),
            "correos_nominal": "; ".join(nominal),
            "correos_dudoso": "; ".join(dudoso),
            "tiene_correo_area": len(area) > 0,
            "solo_nominal": len(area) == 0 and len(nominal) > 0,
        })
    return pd.DataFrame(registros)
