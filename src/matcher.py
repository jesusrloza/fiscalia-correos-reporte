"""Fuzzy matching robusto entre empleados RRHH y User Download."""
import pandas as pd
from rapidfuzz import fuzz, process
from src.data_loader import normalizar_nombre


def _mejor_match(nombre_rrhh: str, nombres_gw: list[str], umbral_dudoso: int) -> tuple:
    """Encuentra el mejor match para un nombre RRHH en la lista de Google Workspace.
    
    Retorna: (indice_mejor, score, nombre_gw_match)
    Si no hay match por encima del umbral_dudoso, retorna (None, 0, None).
    """
    if not nombre_rrhh or not nombres_gw:
        return None, 0, None

    # Usamos token_sort_ratio que es robusto ante cambios de orden
    resultado = process.extractOne(
        nombre_rrhh,
        nombres_gw,
        scorer=fuzz.token_sort_ratio,
        score_cutoff=umbral_dudoso,
    )
    if resultado is None:
        return None, 0, None

    match_str, score, idx = resultado
    return idx, score, match_str


def realizar_matching(
    df_triada: pd.DataFrame,
    df_gw: pd.DataFrame,
    umbral_match: int = 85,
    umbral_dudoso: int = 70,
) -> pd.DataFrame:
    """Realiza fuzzy matching entre la triada y el User Download.
    
    Agrega columnas: email, last_sign_in, match_score, match_tipo, nombre_gw_match
    """
    # Normalizar nombres de RRHH
    df_triada = df_triada.copy()
    df_triada["nombre_norm"] = df_triada["Nombre"].apply(normalizar_nombre)

    nombres_gw = df_gw["nombre_norm_gw"].tolist()

    resultados = []
    for _, row in df_triada.iterrows():
        idx, score, nombre_match = _mejor_match(row["nombre_norm"], nombres_gw, umbral_dudoso)

        if idx is not None:
            fila_gw = df_gw.iloc[idx]
            resultados.append({
                "email": fila_gw["email"],
                "last_sign_in": fila_gw.get("last_sign_in", ""),
                "nombre_gw_match": fila_gw["nombre_completo_gw"],
                "match_score": round(score, 1),
                "match_tipo": "seguro" if score >= umbral_match else "dudoso",
            })
        else:
            resultados.append({
                "email": None,
                "last_sign_in": None,
                "nombre_gw_match": None,
                "match_score": 0,
                "match_tipo": "sin_match",
            })

    df_match = pd.DataFrame(resultados, index=df_triada.index)
    df_triada = pd.concat([df_triada, df_match], axis=1)

    # Solo asignar email cuando el match es seguro
    df_triada.loc[df_triada["match_tipo"] == "dudoso", "email"] = None
    df_triada.loc[df_triada["match_tipo"] == "dudoso", "last_sign_in"] = None

    n_seguro = (df_triada["match_tipo"] == "seguro").sum()
    n_dudoso = (df_triada["match_tipo"] == "dudoso").sum()
    n_sin = (df_triada["match_tipo"] == "sin_match").sum()
    print(f"  → Matches: {n_seguro} seguros, {n_dudoso} dudosos, {n_sin} sin match")

    return df_triada
