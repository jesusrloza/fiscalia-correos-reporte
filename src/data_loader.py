"""Carga y limpieza de archivos de entrada."""
import pandas as pd
from pathlib import Path
from unidecode import unidecode
import sys


def detectar_archivos(inputs_dir: Path) -> tuple[Path, Path]:
    """Detecta automáticamente el archivo de RRHH y el de Google Workspace.
    Retorna: (rrhh_path, gw_path)
    """
    archivos = [f for f in inputs_dir.glob("*") if f.is_file() and not f.name.startswith("~$") and f.suffix.lower() in [".xlsx", ".xls", ".csv"]]
    
    rrhh_path = None
    gw_path = None
    
    # 1. Intentar por nombre de archivo
    for f in archivos:
        name_lower = f.name.lower()
        if any(k in name_lower for k in ["user_download", "workspace", "google", "gw_"]):
            gw_path = f
        elif any(k in name_lower for k in ["usuarios", "activos", "rh", "rrhh", "expediente"]):
            rrhh_path = f

    # 2. Si no se detectó alguno por nombre, o si hay conflicto, analizar estructura
    for f in archivos:
        if f == rrhh_path or f == gw_path:
            continue
        try:
            if f.suffix.lower() == ".csv":
                df = pd.read_csv(f, nrows=10)
            else:
                df = pd.read_excel(f, nrows=10, header=None)
            
            columns_flat = [str(c).lower() for col in df.values for c in col if pd.notna(c)]
            
            any_first_name = any("first name" in c or "email address" in c or "last sign in" in c for c in columns_flat)
            if any_first_name:
                gw_path = f
                continue
                
            any_rrhh = any("curp" in c or "puesto" in c or "estatus" in c or "región" in c for c in columns_flat)
            if any_rrhh:
                rrhh_path = f
                continue
        except Exception:
            pass

    # Fallback por orden alfabético si hay conflicto o falta alguno
    if not rrhh_path or not gw_path:
        xlsx_files = sorted([f for f in archivos if f.suffix.lower() in [".xlsx", ".xls"]])
        if len(xlsx_files) >= 2:
            if not rrhh_path:
                rrhh_path = xlsx_files[1] if "user" in xlsx_files[0].name.lower() else xlsx_files[0]
            if not gw_path:
                gw_path = xlsx_files[0] if "user" in xlsx_files[0].name.lower() else xlsx_files[1]
        elif len(xlsx_files) == 1:
            if not rrhh_path:
                rrhh_path = xlsx_files[0]
            if not gw_path:
                csv_files = [f for f in archivos if f.suffix.lower() == ".csv"]
                if csv_files:
                    gw_path = csv_files[0]

    if not rrhh_path:
        raise FileNotFoundError(f"No se pudo identificar el archivo de RRHH en {inputs_dir}")
    if not gw_path:
        raise FileNotFoundError(f"No se pudo identificar el archivo de Google Workspace (User Download) en {inputs_dir}")
        
    return rrhh_path, gw_path


def cargar_rrhh(inputs_dir: Path, archivo: str | None, header_row: int) -> pd.DataFrame:
    """Carga el archivo de RRHH (Excel) y normaliza columnas."""
    if archivo:
        ruta = inputs_dir / archivo
    else:
        ruta, _ = detectar_archivos(inputs_dir)
    print(f"  → RRHH: {ruta.name}")

    df = pd.read_excel(ruta, header=header_row, engine="openpyxl")
    # Limpiar nombres de columna
    df.columns = [str(c).strip() for c in df.columns]
    # Eliminar filas completamente vacías
    df = df.dropna(how="all").reset_index(drop=True)
    return df


def cargar_user_download(inputs_dir: Path, archivo: str | None) -> pd.DataFrame:
    """Carga el archivo de User Download (CSV o Excel)."""
    if archivo:
        ruta = inputs_dir / archivo
    else:
        _, ruta = detectar_archivos(inputs_dir)
    print(f"  → User Download: {ruta.name}")

    if ruta.suffix == ".csv":
        df = pd.read_csv(ruta)
    else:
        df = pd.read_excel(ruta, engine="openpyxl")

    df.columns = [str(c).strip() for c in df.columns]
    return df


def normalizar_nombre(nombre: str) -> str:
    """Normaliza un nombre para comparación: mayúsculas, sin acentos, sin espacios extra."""
    if not isinstance(nombre, str):
        return ""
    nombre = unidecode(nombre)  # quita acentos/ñ
    nombre = nombre.upper().strip()
    # Quitar espacios múltiples
    nombre = " ".join(nombre.split())
    return nombre


def preparar_nombres_user_download(df: pd.DataFrame) -> pd.DataFrame:
    """Concatena First Name + Last Name y normaliza."""
    col_first = [c for c in df.columns if "first" in c.lower() and "name" in c.lower()]
    col_last = [c for c in df.columns if "last" in c.lower() and "name" in c.lower()]
    col_email = [c for c in df.columns if "email" in c.lower() and "address" in c.lower()]
    col_login = [c for c in df.columns if "last" in c.lower() and "sign" in c.lower()]
    col_status = [c for c in df.columns if "status" in c.lower()]

    if not col_first or not col_last:
        print("  ⚠️ Columnas disponibles:", list(df.columns))
        raise ValueError("No se encontraron columnas First Name / Last Name en User Download")

    df = df.rename(columns={
        col_first[0]: "first_name",
        col_last[0]: "last_name",
        col_email[0] if col_email else "Email Address [Required]": "email",
        col_login[0] if col_login else "Last Sign In [READ ONLY]": "last_sign_in",
    })
    if col_status:
        df = df.rename(columns={col_status[0]: "gw_status"})

    df["nombre_completo_gw"] = (df["first_name"].fillna("") + " " + df["last_name"].fillna("")).str.strip()
    df["nombre_norm_gw"] = df["nombre_completo_gw"].apply(normalizar_nombre)
    return df
