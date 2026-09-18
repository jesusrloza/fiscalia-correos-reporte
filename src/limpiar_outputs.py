"""Elimina archivos generados en outputs/, conservando .gitkeep."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import OUTPUTS_DIR

GITKEEP = ".gitkeep"

SUBDIRS = (
    "triada",
    "organigrama",
    "estructura",
    "estructura/duplicados",
    "politicas",
    "google_workspace",
    "intermedios/organigrama",
)


def limpiar_outputs() -> int:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    removed = 0

    for path in sorted(OUTPUTS_DIR.rglob("*"), reverse=True):
        if path.name == GITKEEP:
            continue
        if path.is_file():
            path.unlink()
            removed += 1
            print(f"  Eliminado: {path.relative_to(OUTPUTS_DIR)}")
        elif path.is_dir() and path != OUTPUTS_DIR:
            try:
                path.rmdir()
            except OSError:
                pass

    for sub in SUBDIRS:
        d = OUTPUTS_DIR / sub
        d.mkdir(parents=True, exist_ok=True)
        gitkeep = d / GITKEEP
        if not gitkeep.exists():
            gitkeep.touch()

    root_gitkeep = OUTPUTS_DIR / GITKEEP
    if not root_gitkeep.exists():
        root_gitkeep.touch()

    return removed


def main() -> None:
    print(f"Limpiando {OUTPUTS_DIR}...")
    count = limpiar_outputs()
    print(f"Listo. {count} archivo(s) eliminado(s)." if count else "No había archivos que eliminar.")


if __name__ == "__main__":
    main()
