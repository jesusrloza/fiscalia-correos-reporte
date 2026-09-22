"""Referencia RRHH de una sola vez (UA + ESTRUCTURA), unida por CURP a PERSONAL ACTIVO."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

from config import (
    INPUTS_DIR,
    INPUTS_RRHH_DIR,
    RRHH_ARCHIVO_SUBDIR,
    RRHH_PERSONAL_FILE_LEGACY,
    RRHH_REFERENCIA_FILE,
    RRHH_REFERENCIA_SUBDIR,
    ESTRUCTURA_RRHH_FILE,
)
from src.fge_reporte.core.personal_activo_adapter import detectar_header_row

COLS_REFERENCIA = (
    "ruta_referencia",
    "telefono_referencia",
    "es_titular_referencia",
    "centro_referencia",
    "categoria_referencia",
    "puesto_en_referencia",
)

_COLS_PROTEGIDAS = frozenset({
    "Puesto", "puesto", "adscripcion", "Adscripción", "ADSCRIPCIÓN",
    "area", "Área", "Estatus", "estatus", "Nombre", "CURP", "curp",
    "Región", "region", "localidad",
})


def _curp_norm(valor) -> str:
    if valor is None:
        return ""
    texto = str(valor).strip().upper()
    if texto in ("NAN", "NONE", ""):
        return ""
    return texto if len(texto) == 18 and texto.isalnum() else ""


def ruta_referencia(inputs_dir: Path | None = None) -> Path:
    base = (inputs_dir or INPUTS_DIR) / "rrhh" if inputs_dir else INPUTS_RRHH_DIR
    if inputs_dir:
        candidato = inputs_dir / "rrhh" / RRHH_REFERENCIA_SUBDIR / RRHH_REFERENCIA_FILE
        if candidato.parent.parent.name != "rrhh":
            candidato = inputs_dir / RRHH_REFERENCIA_SUBDIR / RRHH_REFERENCIA_FILE
        return Path(candidato)
    return INPUTS_RRHH_DIR / RRHH_REFERENCIA_SUBDIR / RRHH_REFERENCIA_FILE


def detectar_archivo_referencia(inputs_dir: Path | None = None) -> Path | None:
    bases = []
    if inputs_dir:
        bases.extend([
            inputs_dir / "rrhh" / RRHH_REFERENCIA_SUBDIR / RRHH_REFERENCIA_FILE,
            inputs_dir / RRHH_REFERENCIA_SUBDIR / RRHH_REFERENCIA_FILE,
        ])
    bases.append(INPUTS_RRHH_DIR / RRHH_REFERENCIA_SUBDIR / RRHH_REFERENCIA_FILE)
    for ruta in bases:
        if ruta.is_file():
            return ruta
    return None


def cargar_referencia(ruta: Path) -> pd.DataFrame:
    df = pd.read_excel(ruta, sheet_name="Referencia", engine="openpyxl")
    df.columns = [str(c).strip() for c in df.columns]
    return df


def unir_referencia_personal(df_personal: pd.DataFrame, df_ref: pd.DataFrame) -> pd.DataFrame:
    """Left-join por CURP. Nunca pisa puesto, adscripción, estatus ni nombre de PA."""
    if df_personal is None or df_personal.empty or df_ref is None or df_ref.empty:
        return df_personal

    out = df_personal.copy()
    col_curp_pa = next((c for c in ("CURP", "curp") if c in out.columns), None)
    col_curp_ref = next((c for c in ("CURP", "curp") if c in df_ref.columns), None)
    if not col_curp_pa or not col_curp_ref:
        return out

    out["_curp_join"] = out[col_curp_pa].map(_curp_norm)
    ref = df_ref.copy()
    ref["_curp_join"] = ref[col_curp_ref].map(_curp_norm)
    ref = ref[ref["_curp_join"] != ""].drop_duplicates(subset=["_curp_join"], keep="first")

    extras = [c for c in COLS_REFERENCIA if c in ref.columns]
    if not extras:
        out = out.drop(columns=["_curp_join"])
        return out

    merged = out.merge(ref[["_curp_join", *extras]], on="_curp_join", how="left", suffixes=("", "_refdup"))
    for col in extras:
        dup = f"{col}_refdup"
        if dup in merged.columns:
            if col in _COLS_PROTEGIDAS:
                merged = merged.drop(columns=[dup])
            else:
                merged[col] = merged[col].where(merged[col].notna(), merged[dup])
                merged = merged.drop(columns=[dup])
    return merged.drop(columns=["_curp_join"])


def unir_referencia_si_existe(df_personal: pd.DataFrame, inputs_dir: Path | None = None) -> pd.DataFrame:
    ruta = detectar_archivo_referencia(inputs_dir)
    if ruta is None:
        return df_personal
    print(f"  -> Referencia RRHH: {ruta}")
    return unir_referencia_personal(df_personal, cargar_referencia(ruta))


def _buscar_ua(rrhh_dir: Path) -> Path | None:
    for candidato in (
        rrhh_dir / RRHH_PERSONAL_FILE_LEGACY,
        rrhh_dir / RRHH_ARCHIVO_SUBDIR / RRHH_PERSONAL_FILE_LEGACY,
    ):
        if candidato.is_file():
            return candidato
    return None


def _texto(valor) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return ""
    texto = str(valor).strip()
    return "" if texto.lower() in ("nan", "none") else texto


def construir_referencia(
    inputs_dir: Path | None = None,
    destino: Path | None = None,
) -> Path:
    """Genera personal_referencia.xlsx desde UA y ESTRUCTURA. No se llama en cada run."""
    rrhh_dir = (inputs_dir / "rrhh") if inputs_dir else INPUTS_RRHH_DIR
    if inputs_dir and not rrhh_dir.is_dir():
        rrhh_dir = inputs_dir

    ruta_ua = _buscar_ua(rrhh_dir)
    if ruta_ua is None:
        raise FileNotFoundError(
            f"No se encontró {RRHH_PERSONAL_FILE_LEGACY} en {rrhh_dir} ni en {RRHH_ARCHIVO_SUBDIR}/. "
            "Hace falta el corte con rutas largas para sembrar la referencia."
        )

    header_ua = detectar_header_row(ruta_ua)
    df_ua = pd.read_excel(ruta_ua, header=header_ua, engine="openpyxl")
    df_ua.columns = [str(c).strip() for c in df_ua.columns]
    df_ua = df_ua.dropna(how="all")

    col_curp = next((c for c in df_ua.columns if str(c).strip().lower() == "curp"), None)
    col_area = next((c for c in df_ua.columns if str(c).strip().lower() in ("área", "area")), None)
    col_tel = next((c for c in df_ua.columns if "telefon" in str(c).lower()), None)
    col_tit = next((c for c in df_ua.columns if "titular" in str(c).lower()), None)
    col_puesto = next((c for c in df_ua.columns if str(c).strip().lower() == "puesto"), None)
    if not col_curp:
        raise ValueError(f"{ruta_ua.name} no tiene columna CURP")

    filas = []
    for _, row in df_ua.iterrows():
        curp = _curp_norm(row.get(col_curp))
        if not curp:
            continue
        filas.append({
            "CURP": curp,
            "ruta_referencia": _texto(row.get(col_area)) if col_area else "",
            "telefono_referencia": _texto(row.get(col_tel)) if col_tel else "",
            "es_titular_referencia": _texto(row.get(col_tit)) if col_tit else "",
            "puesto_en_referencia": _texto(row.get(col_puesto)) if col_puesto else "",
            "centro_referencia": "",
            "categoria_referencia": "",
        })
    df_ref = pd.DataFrame(filas).drop_duplicates(subset=["CURP"], keep="first")

    ruta_est = rrhh_dir / ESTRUCTURA_RRHH_FILE
    n_est = 0
    if ruta_est.is_file():
        df_est = pd.read_excel(ruta_est, header=0, engine="openpyxl")
        df_est.columns = [str(c).strip() for c in df_est.columns]
        col_e_curp = next((c for c in df_est.columns if str(c).strip().lower() == "curp"), None)
        col_centro = next((c for c in df_est.columns if str(c).strip().lower() == "centro"), None)
        col_cat = next((c for c in df_est.columns if str(c).strip().lower() == "categoria"), None)
        if col_e_curp:
            est_map: dict[str, dict] = {}
            for _, row in df_est.iterrows():
                curp = _curp_norm(row.get(col_e_curp))
                if not curp:
                    continue
                est_map[curp] = {
                    "centro_referencia": _texto(row.get(col_centro)) if col_centro else "",
                    "categoria_referencia": _texto(row.get(col_cat)) if col_cat else "",
                }
            n_est = len(est_map)
            df_ref["centro_referencia"] = df_ref["CURP"].map(
                lambda c: est_map.get(c, {}).get("centro_referencia", "")
            )
            df_ref["categoria_referencia"] = df_ref["CURP"].map(
                lambda c: est_map.get(c, {}).get("categoria_referencia", "")
            )
            solo_est = [
                {
                    "CURP": curp,
                    "ruta_referencia": "",
                    "telefono_referencia": "",
                    "es_titular_referencia": "",
                    "puesto_en_referencia": "",
                    "centro_referencia": vals["centro_referencia"],
                    "categoria_referencia": vals["categoria_referencia"],
                }
                for curp, vals in est_map.items()
                if curp not in set(df_ref["CURP"])
            ]
            if solo_est:
                df_ref = pd.concat([df_ref, pd.DataFrame(solo_est)], ignore_index=True)

    destino = destino or (rrhh_dir / RRHH_REFERENCIA_SUBDIR / RRHH_REFERENCIA_FILE)
    destino.parent.mkdir(parents=True, exist_ok=True)

    meta = pd.DataFrame(
        [
            {"clave": "generado", "valor": datetime.now().isoformat(timespec="seconds")},
            {"clave": "origen_ua", "valor": str(ruta_ua)},
            {"clave": "filas_ua", "valor": len(df_ua)},
            {"clave": "origen_estructura", "valor": str(ruta_est) if ruta_est.is_file() else ""},
            {"clave": "filas_estructura_con_curp", "valor": n_est},
            {"clave": "filas_referencia", "valor": len(df_ref)},
            {
                "clave": "nota",
                "valor": "Corte de referencia; no pisa puesto ni adscripción de PERSONAL ACTIVO.xlsx",
            },
        ]
    )

    with pd.ExcelWriter(destino, engine="openpyxl") as writer:
        df_ref.to_excel(writer, sheet_name="Referencia", index=False)
        meta.to_excel(writer, sheet_name="Metadatos", index=False)

    print(f"  -> Referencia escrita: {destino} ({len(df_ref)} filas)")
    return destino


def main() -> int:
    construir_referencia()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
