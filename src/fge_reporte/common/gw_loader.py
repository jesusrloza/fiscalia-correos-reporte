"""Carga de archivos de Google Workspace (User Download)."""
import pandas as pd
from pathlib import Path

from config import INPUTS_GENERATED_DIR
from src.fge_reporte.common.text import normalizar_nombre


def _es_archivo_raw(f: Path) -> bool:
    """Excluye artefactos generados y temporales de Excel."""
    if not f.is_file() or f.name.startswith("~$"):
        return False
    if f.suffix.lower() not in (".xlsx", ".xls", ".csv"):
        return False
    try:
        f.relative_to(INPUTS_GENERATED_DIR)
        return False
    except ValueError:
        return True


def detectar_archivos_gw_rrhh(inputs_dir: Path) -> tuple[Path, Path]:
    """Detecta RRHH y User Download, excluyendo el consolidado de organigrama."""
    archivos = [f for f in inputs_dir.glob("*") if _es_archivo_raw(f)]

    organigrama_keys = ("consolidado", "correos_consolidado", "fge_correos", "organigrama")
    gw_keys = ("user_download", "workspace", "google", "gw_")
    rrhh_keys = ("usuarios", "activos", "rh", "rrhh", "expediente")

    rrhh_path = None
    gw_path = None

    for f in archivos:
        name_lower = f.name.lower()
        if any(k in name_lower for k in organigrama_keys):
            continue
        if any(k in name_lower for k in gw_keys):
            gw_path = f
        elif any(k in name_lower for k in rrhh_keys):
            rrhh_path = f

    for f in archivos:
        if any(k in f.name.lower() for k in organigrama_keys):
            continue
        if f in (rrhh_path, gw_path):
            continue
        try:
            if f.suffix.lower() == ".csv":
                df = pd.read_csv(f, nrows=10)
                columns_flat = [str(c).lower() for c in df.columns]
            else:
                df = pd.read_excel(f, nrows=10, header=None)
                columns_flat = [str(c).lower() for col in df.values for c in col if pd.notna(c)]

            if any("first name" in c or "email address" in c or "last sign in" in c for c in columns_flat):
                gw_path = f
                continue
            if any("curp" in c or "puesto" in c or "estatus" in c for c in columns_flat):
                rrhh_path = f
        except Exception:
            pass

    if not rrhh_path or not gw_path:
        candidatos = sorted(
            f for f in archivos
            if not any(k in f.name.lower() for k in organigrama_keys)
            and f.suffix.lower() in (".xlsx", ".xls")
        )
        if len(candidatos) >= 2:
            if not rrhh_path:
                rrhh_path = candidatos[1] if "user" in candidatos[0].name.lower() else candidatos[0]
            if not gw_path:
                gw_path = candidatos[0] if "user" in candidatos[0].name.lower() else candidatos[1]
        elif len(candidatos) == 1:
            if not rrhh_path:
                rrhh_path = candidatos[0]
            csv_files = [f for f in archivos if f.suffix.lower() == ".csv"]
            if not gw_path and csv_files:
                gw_path = csv_files[0]

    if not rrhh_path:
        raise FileNotFoundError(f"No se pudo identificar el archivo de RRHH en {inputs_dir}")
    if not gw_path:
        raise FileNotFoundError(f"No se pudo identificar User Download en {inputs_dir}")
    return rrhh_path, gw_path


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


def detectar_archivo_organigrama(
    inputs_dir: Path,
    archivo: str | None,
    generated_dir: Path | None = None,
) -> Path:
    generated_dir = generated_dir or INPUTS_GENERATED_DIR

    if archivo:
        for base in (generated_dir, inputs_dir):
            ruta = base / archivo
            if ruta.exists():
                return ruta
        ruta = inputs_dir / archivo
        raise FileNotFoundError(f"No se encontró organigrama: {ruta}")

    for directorio in (generated_dir, inputs_dir):
        encontrado = _buscar_consolidado_organigrama(directorio)
        if encontrado:
            return encontrado

    raise FileNotFoundError(
        f"No se pudo identificar consolidado de organigrama en {generated_dir} ni {inputs_dir}"
    )


def detectar_archivo_estructura(inputs_dir: Path, archivo: str | None) -> Path:
    if archivo:
        ruta = inputs_dir / archivo
        if not ruta.exists():
            raise FileNotFoundError(f"No se encontró estructura: {ruta}")
        return ruta

    keys = ("estructura", "dgtipe", "seguridad-correo")
    candidatos = [f for f in inputs_dir.glob("*.xlsx") if _es_archivo_raw(f)]
    for f in sorted(candidatos, key=lambda p: p.stat().st_mtime, reverse=True):
        if any(k in f.name.lower() for k in keys):
            return f

    raise FileNotFoundError(f"No se pudo identificar Excel de estructura en {inputs_dir}")


def detectar_user_download(inputs_dir: Path, archivo: str | None) -> Path:
    if archivo:
        ruta = inputs_dir / archivo
        if not ruta.exists():
            raise FileNotFoundError(f"No se encontró User Download: {ruta}")
        return ruta
    _, ruta = detectar_archivos_gw_rrhh(inputs_dir)
    return ruta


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

    df = df.rename(columns=rename)
    df["email"] = df["email"].astype(str).str.strip().str.lower()
    df["nombre_completo_gw"] = (df["first_name"].fillna("") + " " + df["last_name"].fillna("")).str.strip()
    df["nombre_norm_gw"] = df["nombre_completo_gw"].apply(normalizar_nombre)
    df["local_part"] = df["email"].str.split("@").str[0]
    return df


def indice_gw_por_email(df_gw: pd.DataFrame) -> pd.DataFrame:
    """Índice único por email (último registro si hay duplicados)."""
    return df_gw.drop_duplicates(subset=["email"], keep="last").set_index("email")
