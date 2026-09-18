"""Cruce RRHH ↔ User Download: CURP → nombre exacto → fuzzy (solo el GW que reciba el caller)."""
from __future__ import annotations

import pandas as pd
from rapidfuzz import fuzz, process

from src.fge_reporte.common.funnel import parsear_fecha
from src.fge_reporte.common.text import normalizar_nombre
from src.fge_reporte.organigrama.email_classifier import clasificar_correo, construir_indice_nominales_gw


def _curp_valido(valor) -> bool:
    if valor is None:
        return False
    try:
        if pd.isna(valor):
            return False
    except (TypeError, ValueError):
        pass
    s = str(valor).strip().upper()
    return len(s) == 18 and s.isalnum()


def _extraer_apellidos(nombre_norm: str) -> str:
    if not nombre_norm:
        return ""
    tokens = nombre_norm.split()
    if len(tokens) >= 2:
        return " ".join(tokens[-2:])
    return tokens[0]


def _curp_rrhh(row: pd.Series) -> str | None:
    for clave in ("CURP", "curp"):
        if clave in row.index and _curp_valido(row.get(clave)):
            return str(row.get(clave)).strip().upper()
    return None


def _mejor_match(nombre_rrhh, apellidos_rrhh, nombres_gw, apellidos_gw, umbral_dudoso, umbral_apellido):
    if not nombre_rrhh or not nombres_gw:
        return None, 0, 0, None

    resultado = process.extractOne(
        nombre_rrhh, nombres_gw, scorer=fuzz.token_sort_ratio, score_cutoff=umbral_dudoso,
    )
    if resultado is None:
        return None, 0, 0, None

    match_str, score, idx = resultado
    apellidos_match = apellidos_gw[idx] if idx < len(apellidos_gw) else ""
    score_apellido = fuzz.token_sort_ratio(apellidos_rrhh, apellidos_match)
    if score_apellido < umbral_apellido:
        return None, 0, round(score_apellido, 1), None
    return idx, score, round(score_apellido, 1), match_str


def _indices_gw(df_gw: pd.DataFrame) -> tuple[dict[str, list[int]], dict[str, list[int]]]:
    por_curp: dict[str, list[int]] = {}
    por_nombre: dict[str, list[int]] = {}
    for pos, (_, row) in enumerate(df_gw.iterrows()):
        curp = row.get("curp") if "curp" in df_gw.columns else None
        if _curp_valido(curp):
            por_curp.setdefault(str(curp).strip().upper(), []).append(pos)
        nom = row.get("nombre_norm_gw")
        if nom:
            por_nombre.setdefault(nom, []).append(pos)
    return por_curp, por_nombre


def _filas_por_pos(df_gw: pd.DataFrame, posiciones: list[int]) -> list[pd.Series]:
    return [df_gw.iloc[i] for i in posiciones]


def _principal_por_acceso(filas: list[pd.Series]) -> pd.Series:
    mejor = filas[0]
    mejor_fecha = parsear_fecha(mejor.get("last_sign_in"))
    for fila in filas[1:]:
        fecha = parsear_fecha(fila.get("last_sign_in"))
        if fecha is not None and (mejor_fecha is None or fecha > mejor_fecha):
            mejor = fila
            mejor_fecha = fecha
    return mejor


def _emails_unicos(principal: pd.Series, filas: list[pd.Series]) -> list[str]:
    ordenados = [principal, *[f for f in filas if f.get("email") != principal.get("email")]]
    emails: list[str] = []
    for fila in ordenados:
        email = fila.get("email")
        if email and email not in emails:
            emails.append(email)
    return emails


def _resultado_identidad(filas: list[pd.Series], metodo: str) -> dict:
    principal = _principal_por_acceso(filas)
    return {
        "email": principal.get("email"),
        "last_sign_in": principal.get("last_sign_in", ""),
        "nombre_gw_match": principal.get("nombre_completo_gw"),
        "match_score": 100.0,
        "match_score_apellido": 100.0,
        "match_tipo": "seguro",
        "emails": _emails_unicos(principal, filas),
        "metodo_cruce": metodo,
    }


def _resultado_vacio(match_tipo: str, metodo: str, score: float = 0, score_apellido: float = 0) -> dict:
    return {
        "email": None,
        "last_sign_in": None,
        "nombre_gw_match": None,
        "match_score": score,
        "match_score_apellido": score_apellido,
        "match_tipo": match_tipo,
        "emails": [],
        "metodo_cruce": metodo,
    }


def filtrar_nominales_gw(df_gw: pd.DataFrame) -> pd.DataFrame:
    """Cuentas clasificadas como nominales (sin tokens de organigrama)."""
    if df_gw is None or df_gw.empty:
        return df_gw.copy() if df_gw is not None else pd.DataFrame()

    df = df_gw.copy()
    if "local_part" not in df.columns:
        df["local_part"] = df["email"].astype(str).str.split("@").str[0]
    indice = construir_indice_nominales_gw(df)
    tokens: set[str] = set()
    clasificaciones = []
    for _, row in df.iterrows():
        local = row.get("local_part")
        clasif, _conf, _regla = clasificar_correo(local, indice, tokens)
        clasificaciones.append(clasif)
    df["clasificacion"] = clasificaciones
    return df[df["clasificacion"] == "nominal"].copy()


def realizar_matching(
    df_triada: pd.DataFrame,
    df_gw: pd.DataFrame,
    umbral_match: int = 85,
    umbral_dudoso: int = 70,
    umbral_apellido: int = 80,
) -> pd.DataFrame:
    df_triada = df_triada.copy()
    df_triada["nombre_norm"] = df_triada["Nombre"].apply(normalizar_nombre)
    df_triada["apellidos_norm"] = df_triada["nombre_norm"].apply(_extraer_apellidos)

    if df_gw is None or df_gw.empty:
        vacio = [_resultado_vacio("sin_match", "sin_match") for _ in range(len(df_triada))]
        df_triada = pd.concat([df_triada, pd.DataFrame(vacio, index=df_triada.index)], axis=1)
        print("  -> Matches: 0 seguros, 0 dudosos, {0} sin match".format(len(df_triada)))
        return df_triada

    df_gw = df_gw.reset_index(drop=True)
    por_curp, por_nombre = _indices_gw(df_gw)
    nombres_gw = df_gw["nombre_norm_gw"].tolist() if "nombre_norm_gw" in df_gw.columns else []
    if "last_name" in df_gw.columns:
        apellidos_gw = df_gw["last_name"].apply(normalizar_nombre).tolist()
    else:
        apellidos_gw = [""] * len(df_gw)

    resultados = []
    for _, row in df_triada.iterrows():
        curp = _curp_rrhh(row)
        if curp and curp in por_curp:
            resultados.append(
                _resultado_identidad(_filas_por_pos(df_gw, por_curp[curp]), "curp_exacto")
            )
            continue

        nombre = row.get("nombre_norm")
        if nombre and nombre in por_nombre:
            resultados.append(
                _resultado_identidad(_filas_por_pos(df_gw, por_nombre[nombre]), "nombre_exacto")
            )
            continue

        idx, score, score_apellido, _nombre_match = _mejor_match(
            row["nombre_norm"], row["apellidos_norm"],
            nombres_gw, apellidos_gw, umbral_dudoso, umbral_apellido,
        )
        if idx is None:
            resultados.append(_resultado_vacio("sin_match", "sin_match", 0, score_apellido))
            continue

        fila_gw = df_gw.iloc[idx]
        if score >= umbral_match:
            resultados.append({
                "email": fila_gw["email"],
                "last_sign_in": fila_gw.get("last_sign_in", ""),
                "nombre_gw_match": fila_gw.get("nombre_completo_gw"),
                "match_score": round(score, 1),
                "match_score_apellido": score_apellido,
                "match_tipo": "seguro",
                "emails": [fila_gw["email"]] if fila_gw.get("email") else [],
                "metodo_cruce": "fuzzy",
            })
        else:
            resultados.append(_resultado_vacio("dudoso", "fuzzy", round(score, 1), score_apellido))

    df_triada = pd.concat([df_triada, pd.DataFrame(resultados, index=df_triada.index)], axis=1)

    n_seguro = int((df_triada["match_tipo"] == "seguro").sum())
    n_dudoso = int((df_triada["match_tipo"] == "dudoso").sum())
    n_sin = int((df_triada["match_tipo"] == "sin_match").sum())
    print(f"  -> Matches: {n_seguro} seguros, {n_dudoso} dudosos, {n_sin} sin match")
    return df_triada
