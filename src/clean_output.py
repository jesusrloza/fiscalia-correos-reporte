"""Elimina los archivos generados en outputs/, conservando .gitkeep."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import OUTPUTS_DIR

GITKEEP = ".gitkeep"


def clean_outputs() -> int:
    """Borra el contenido de outputs/ excepto .gitkeep. Retorna cantidad de archivos eliminados."""
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    gitkeep = OUTPUTS_DIR / GITKEEP
    if not gitkeep.exists():
        gitkeep.touch()

    removed = 0
    for path in OUTPUTS_DIR.iterdir():
        if path.name == GITKEEP:
            continue
        if path.is_file():
            path.unlink()
            removed += 1
            print(f"  Eliminado: {path.name}")

    return removed


def main() -> None:
    print(f"Limpiando {OUTPUTS_DIR}...")
    count = clean_outputs()
    if count:
        print(f"Listo. {count} archivo(s) eliminado(s).")
    else:
        print("No había archivos que eliminar.")


if __name__ == "__main__":
    main()
