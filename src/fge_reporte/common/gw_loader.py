"""Carga de archivos de Google Workspace (User Download) e insumos externos."""
import re
import warnings
from datetime import datetime
from pathlib import Path

import pandas as pd

from config import (
    INPUTS_DIR,
    INPUTS_GW_DIR,
    INPUTS_LEGACY_GENERATED_DIR,
    INPUTS_LEGACY_RAW_DIR,
    INPUTS_ORGANIGRAMA_DIR,
    INPUTS_RRHH_DIR,
    RRHH_PERSONAL_FILE,
    RRHH_PERSONAL_FILE_LEGACY,
)
from src.fge_reporte.common.text import normalizar_nombre
from src.fge_reporte.core.personal_activo_adapter import (
    columnas_parecen_personal,
    detectar_header_row,
)

_RRHH_SKIP_SUBDIRS = frozenset({"archivo", "referencia"})

_LEGACY_RAW_WARNED = False
_LEGACY_GENERATED_WARNED = False


def _warn_legacy_raw() -> None:
    global _LEGACY_RAW_WARNED
    if _LEGACY_RAW_WARNED or not INPUTS_LEGACY_RAW_DIR.is_dir():
        return
    if any(INPUTS_LEGACY_RAW_DIR.iterdir()):
        warnings.warn(
            "inputs/raw/ está deprecado. Use inputs/{google_workspace,rrhh,organigrama}/.",
            DeprecationWarning,
            stacklevel=3,
        )
        _LEGACY_RAW_WARNED = True


def _warn_legacy_generated() -> None:
    global _LEGACY_GENERATED_WARNED
    if _LEGACY_GENERATED_WARNED or not INPUTS_LEGACY_GENERATED_DIR.is_dir():
        return
    if any(INPUTS_LEGACY_GENERATED_DIR.iterdir()):
        warnings.warn(
            "inputs/generated/ está deprecado. Los intermedios viven en outputs/intermedios/organigrama/.",
            DeprecationWarning,
            stacklevel=3,
        )
        _LEGACY_GENERATED_WARNED = True


def _directorios_busqueda_insumos() -> list[Path]:
    _warn_legacy_raw()
    return [
        INPUTS_GW_DIR,
        INPUTS_RRHH_DIR,
        INPUTS_ORGANIGRAMA_DIR,
        INPUTS_LEGACY_RAW_DIR / "google_workspace",
        INPUTS_LEGACY_RAW_DIR / "rrhh",
        INPUTS_LEGACY_RAW_DIR / "organigrama",
        INPUTS_LEGACY_RAW_DIR,
        INPUTS_DIR,
    ]


def _directorios_excluidos() -> list[Path]:
    return [INPUTS_LEGACY_GENERATED_DIR]


def _resolver_ruta(nombre: str | Path, bases: list[Path]) -> Path | None:
    nombre = Path(nombre)
    if nombre.is_absolute() and nombre.is_file():
        return nombre
    for base in bases:
        candidato = base / nombre
        if candidato.is_file():
            return candidato
    return None


def _esta_en_directorio_excluido(f: Path) -> bool:
    parts_lower = {p.lower() for p in f.parts}
    if parts_lower & _RRHH_SKIP_SUBDIRS:
        return True
    for excluido in _directorios_excluidos():
        try:
            f.relative_to(excluido)
            return True
        except ValueError:
            continue
    return False


def iter_archivos_insumos(inputs_dir: Path | None = None) -> list[Path]:
    """Lista archivos de insumos en inputs/{categoria}/ e inputs/ (raíz legacy)."""
    _warn_legacy_generated()
    bases = _directorios_busqueda_insumos()
    if inputs_dir and inputs_dir not in bases:
        bases.append(inputs_dir)

    vistos: set[Path] = set()
    archivos: list[Path] = []

    for base in bases:
        if not base.is_dir():
            continue
        patrones = [base.glob("*")] if base == INPUTS_DIR else [base.glob("*"), base.rglob("*")]
        for glob_iter in patrones:
            for f in glob_iter:
                if not f.is_file() or f.name.startswith("~$"):
                    continue
                if f.suffix.lower() not in (".xlsx", ".xls", ".csv"):
                    continue
                if _esta_en_directorio_excluido(f):
                    continue
                try:
                    resolved = f.resolve()
                    if resolved in vistos:
                        continue
                    vistos.add(resolved)
                    archivos.append(f)
                except OSError:
                    continue
    return archivos


# Alias retrocompatible
iter_archivos_raw = iter_archivos_insumos

_ORGANIGRAMA_KEYS = ("consolidado", "fge_correos", "correos_consolidado")
_RRHH_PERSONAL_KEYS = ("usuarios", "activos", "rh", "rrhh", "expediente", "personal activo", "personal_activo")
_GW_KEYS = ("user_download", "workspace", "google", "gw_")


def _bases_rrhh_personal(inputs_dir: Path) -> list[Path]:
    _warn_legacy_raw()
    bases = [
        INPUTS_RRHH_DIR,
        INPUTS_LEGACY_RAW_DIR / "rrhh",
        INPUTS_LEGACY_RAW_DIR,
        inputs_dir,
    ]
    return [b for b in bases if b.is_dir() or b == inputs_dir]


def _bases_user_download(inputs_dir: Path) -> list[Path]:
    _warn_legacy_raw()
    bases = [
        INPUTS_GW_DIR,
        INPUTS_LEGACY_RAW_DIR / "google_workspace",
        INPUTS_LEGACY_RAW_DIR,
        inputs_dir,
    ]
    return [b for b in bases if b.is_dir() or b == inputs_dir]


def _es_archivo_organigrama(nombre: str) -> bool:
    name_lower = nombre.lower()
    if name_lower == "estructura.xlsx":
        return True
    return any(k in name_lower for k in _ORGANIGRAMA_KEYS)


def _columnas_rrhh_personal(ruta: Path, header_row: int) -> list[str]:
    df = pd.read_excel(ruta, header=header_row, nrows=1, engine="openpyxl")
    return [str(c).strip() for c in df.columns]


def _validar_rrhh_personal(ruta: Path, header_row: int | None = None) -> None:
    if header_row is None:
        header_row = detectar_header_row(ruta)
    columnas = _columnas_rrhh_personal(ruta, header_row)
    if not columnas_parecen_personal(columnas):
        raise ValueError(
            f"El archivo {ruta.name} no parece ser personal activo de RRHH "
            f"(se esperan columnas Puesto y CURP/Estatus). "
            f"Coloque el export en inputs/rrhh/{RRHH_PERSONAL_FILE}"
        )


def detectar_archivo_rrhh_personal(inputs_dir: Path, archivo: str | None = None) -> Path:
    """Detecta el Excel de personal activo (triada/políticas), acotado a inputs/rrhh/."""
    bases = _bases_rrhh_personal(inputs_dir)

    if archivo:
        ruta = _resolver_ruta(archivo, bases)
        if ruta and not _esta_en_directorio_excluido(ruta):
            _validar_rrhh_personal(ruta)
            return ruta
        raise FileNotFoundError(
            f"No se encontró RRHH personal: {archivo}. "
            f"Se espera en inputs/rrhh/{RRHH_PERSONAL_FILE}"
        )

    for preferido in (RRHH_PERSONAL_FILE, RRHH_PERSONAL_FILE_LEGACY):
        ruta = _resolver_ruta(preferido, bases)
        if ruta and not _esta_en_directorio_excluido(ruta):
            try:
                _validar_rrhh_personal(ruta)
                return ruta
            except ValueError:
                continue

    candidatos: list[Path] = []
    for base in (INPUTS_RRHH_DIR, INPUTS_LEGACY_RAW_DIR / "rrhh"):
        if not base.is_dir():
            continue
        for f in sorted(base.glob("*.xlsx")):
            if f.name.startswith("~$") or _es_archivo_organigrama(f.name):
                continue
            if _esta_en_directorio_excluido(f):
                continue
            name_lower = f.name.lower()
            if any(k in name_lower for k in _RRHH_PERSONAL_KEYS):
                candidatos.append(f)

    for f in candidatos:
        try:
            _validar_rrhh_personal(f)
            return f
        except ValueError:
            continue

    raise FileNotFoundError(
        f"No se encontró {RRHH_PERSONAL_FILE} en inputs/rrhh/. "
        "Coloque el export de personal activo de RRHH en esa carpeta."
    )


def detectar_archivos_gw_rrhh(inputs_dir: Path) -> tuple[Path, Path]:
    """Detecta RRHH personal y User Download (retrocompatible)."""
    return detectar_archivo_rrhh_personal(inputs_dir), detectar_user_download(inputs_dir, None)


def _buscar_consolidado_organigrama(directorio: Path) -> Path | None:
    keys = ("consolidado", "correos_consolidado", "fge_correos", "organigrama")
    if not directorio.is_dir():
        return None

    for f in sorted(directorio.glob("*.xlsx")):
        if f.name.startswith("~$"):
            continue
        if any(k in f.name.lower() for k in keys):
            return f

    for f in sorted(directorio.glob("*.xlsx")):
        if f.name.startswith("~$") or "user_download" in f.name.lower():
            continue
        try:
            raw = pd.read_excel(f, nrows=8, header=None)
            flat = " ".join(str(c).lower() for col in raw.values for c in col if pd.notna(c))
            if "unidad responsable" in flat and "correos verificados" in flat:
                return f
        except Exception:
            pass
    return None


def consolidado_organigrama_disponible(directorio: Path | None = None) -> Path | None:
    """Ruta del catálogo v5 si existe en inputs/organigrama (o el directorio dado)."""
    if directorio is not None:
        return _buscar_consolidado_organigrama(directorio)
    encontrado = _buscar_consolidado_organigrama(INPUTS_ORGANIGRAMA_DIR)
    if encontrado:
        return encontrado
    _warn_legacy_generated()
    return _buscar_consolidado_organigrama(INPUTS_LEGACY_GENERATED_DIR)


def detectar_archivo_organigrama(
    inputs_dir: Path,
    archivo: str | None = None,
    intermedios_dir: Path | None = None,
) -> Path:
    """Localiza el Excel de organigrama v5 en inputs/organigrama/."""
    bases = [
        INPUTS_ORGANIGRAMA_DIR,
        inputs_dir / "organigrama",
        INPUTS_LEGACY_RAW_DIR / "organigrama",
        INPUTS_LEGACY_RAW_DIR,
        inputs_dir,
    ]
    if intermedios_dir:
        bases.append(intermedios_dir)

    if archivo and archivo != "auto":
        ruta = _resolver_ruta(archivo, bases)
        if ruta:
            return ruta
        raise FileNotFoundError(f"No se encontró organigrama: {archivo}")

    for base in bases:
        encontrado = _buscar_consolidado_organigrama(base)
        if encontrado:
            return encontrado

    raise FileNotFoundError(
        f"No se pudo identificar el catálogo de organigrama v5 en {INPUTS_ORGANIGRAMA_DIR}. "
        "Coloque FGE_Correos_Organigrama_Consolidado_v5.xlsx en inputs/organigrama/."
    )


def detectar_archivo_estructura_rrhh(inputs_dir: Path, archivo: str | None = None) -> Path:
    bases = [
        INPUTS_RRHH_DIR,
        INPUTS_LEGACY_RAW_DIR / "rrhh",
        INPUTS_LEGACY_RAW_DIR,
        inputs_dir,
    ]
    if archivo:
        ruta = _resolver_ruta(archivo, bases)
        if ruta:
            return ruta
        raise FileNotFoundError(f"No se encontró ESTRUCTURA RRHH: {archivo}")

    for f in iter_archivos_insumos(inputs_dir):
        if f.name.upper() == "ESTRUCTURA.XLSX":
            return f

    raise FileNotFoundError(f"No se encontró ESTRUCTURA.xlsx en {inputs_dir}")


_RE_FECHA_USER_DOWNLOAD = re.compile(r"(\d{2})(\d{2})(\d{4})_(\d{2})(\d{2})(\d{2})")


def _clave_recencia_user_download(ruta: Path) -> tuple[datetime, float]:
    """Fecha DDMMYYYY_HHMMSS del nombre del export; si no cuadra, la fecha de modificación."""
    mtime = ruta.stat().st_mtime
    m = _RE_FECHA_USER_DOWNLOAD.search(ruta.name)
    if m:
        d, mo, y, h, mi, s = (int(g) for g in m.groups())
        try:
            return datetime(y, mo, d, h, mi, s), mtime
        except ValueError:
            pass
    return datetime.fromtimestamp(mtime), mtime


def detectar_user_download(inputs_dir: Path, archivo: str | None) -> Path:
    bases = _bases_user_download(inputs_dir)
    if archivo:
        ruta = _resolver_ruta(archivo, bases)
        if ruta and ruta.is_file():
            return ruta
        raise FileNotFoundError(f"No se encontró User Download: {archivo}")

    candidatos: list[Path] = []
    for base in bases:
        if not base.is_dir():
            continue
        for f in base.glob("*"):
            if not f.is_file() or f.name.startswith("~$"):
                continue
            if f.suffix.lower() not in (".xlsx", ".xls", ".csv"):
                continue
            name_lower = f.name.lower()
            if any(k in name_lower for k in _GW_KEYS):
                candidatos.append(f)

    if candidatos:
        return max(candidatos, key=_clave_recencia_user_download)

    for base in bases:
        if not base.is_dir():
            continue
        for f in sorted(base.glob("*")):
            if not f.is_file() or f.name.startswith("~$"):
                continue
            if f.suffix.lower() not in (".xlsx", ".xls", ".csv"):
                continue
            try:
                if f.suffix.lower() == ".csv":
                    df = pd.read_csv(f, nrows=5)
                    columns_flat = [str(c).lower() for c in df.columns]
                else:
                    df = pd.read_excel(f, nrows=5, engine="openpyxl")
                    columns_flat = [str(c).lower() for c in df.columns]
                if any(
                    "first name" in c or "email address" in c or "last sign in" in c
                    for c in columns_flat
                ):
                    return f
            except Exception:
                continue

    raise FileNotFoundError(
        f"No se pudo identificar User Download en inputs/google_workspace/. "
        "Coloque el export de Google Admin allí."
    )


def cargar_user_download(inputs_dir: Path, archivo: str | None) -> pd.DataFrame:
    ruta = detectar_user_download(inputs_dir, archivo)
    print(f"  -> User Download: {ruta.name}")

    if ruta.suffix.lower() == ".csv":
        df = pd.read_csv(ruta)
    else:
        df = pd.read_excel(ruta, engine="openpyxl")

    df.columns = [str(c).strip() for c in df.columns]
    return df


def preparar_nombres_user_download(df: pd.DataFrame) -> pd.DataFrame:
    col_first = [c for c in df.columns if "first" in c.lower() and "name" in c.lower()]
    col_last = [c for c in df.columns if "last" in c.lower() and "name" in c.lower()]
    col_email = [c for c in df.columns if "email" in c.lower() and "address" in c.lower()]
    col_login = [c for c in df.columns if "last" in c.lower() and "sign" in c.lower()]
    col_status = [c for c in df.columns if "status" in c.lower()]
    col_dept = [c for c in df.columns if c.lower() == "department"]
    col_org = [c for c in df.columns if "org unit" in c.lower()]
    col_curp = [c for c in df.columns if "curp" in c.lower()]
    col_created = [
        c for c in df.columns
        if "creation" in c.lower() and "time" in c.lower()
    ]

    if not col_first or not col_last:
        raise ValueError(f"No se encontraron columnas First/Last Name. Columnas: {list(df.columns)}")

    rename = {
        col_first[0]: "first_name",
        col_last[0]: "last_name",
        col_email[0] if col_email else "Email Address [Required]": "email",
        col_login[0] if col_login else "Last Sign In [READ ONLY]": "last_sign_in",
    }
    if col_status:
        rename[col_status[0]] = "gw_status"
    if col_dept:
        rename[col_dept[0]] = "department"
    if col_org:
        rename[col_org[0]] = "org_unit_path"
    if col_curp:
        rename[col_curp[0]] = "curp"
    if col_created:
        rename[col_created[0]] = "creation_time"

    df = df.rename(columns=rename)
    df["email"] = df["email"].astype(str).str.strip().str.lower()
    df["nombre_completo_gw"] = (df["first_name"].fillna("") + " " + df["last_name"].fillna("")).str.strip()
    df["nombre_norm_gw"] = df["nombre_completo_gw"].apply(normalizar_nombre)
    df["local_part"] = df["email"].str.split("@").str[0]
    if "creation_time" not in df.columns:
        df["creation_time"] = pd.NA
    return df


def indice_gw_por_email(df_gw: pd.DataFrame) -> pd.DataFrame:
    """Índice único por email (último registro si hay duplicados)."""
    return df_gw.drop_duplicates(subset=["email"], keep="last").set_index("email")
