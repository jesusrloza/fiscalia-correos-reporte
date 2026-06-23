"""Carga y limpieza de archivos de entrada."""
import pandas as pd
from pathlib import Path
from unidecode import unidecode
import sys


def _auto_detectar(directorio: Path, extensiones: list[str]) -> Path:
    """Detecta automáticamente el primer archivo con la extensión dada."""
    for ext in extensiones:
        archivos = sorted(directorio.glob(f"*{ext}"))
        # Excluir archivos temporales de Excel
        archivos = [a for a in archivos if not a.name.startswith("~$")]
        if archivos:
            return archivos[0]
    raise FileNotFoundError(
        f"No se encontró ningún archivo {extensiones} en {directorio}"
    )


def cargar_rrhh(inputs_dir: Path, archivo: str | None, header_row: int) -> pd.DataFrame:
    """Carga el archivo de RRHH (Excel) y normaliza columnas."""
    if archivo:
        ruta = inputs_dir / archivo
    else:
        ruta = _auto_detectar(inputs_dir, [".xlsx", ".xls"])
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
        # Intentar CSV primero, luego Excel
        try:
            ruta = _auto_detectar(inputs_dir, [".csv"])
        except FileNotFoundError:
            # Si hay más de un xlsx, tomar el segundo (el primero es RRHH)
            archivos_xlsx = sorted(
                [f for f in inputs_dir.glob("*.xlsx") if not f.name.startswith("~$")]
            )
            if len(archivos_xlsx) >= 2:
                ruta = archivos_xlsx[1]
            elif archivos_xlsx:
                ruta = archivos_xlsx[0]
            else:
                raise FileNotFoundError(
                    f"No se encontró archivo de User Download en {inputs_dir}"
                )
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
