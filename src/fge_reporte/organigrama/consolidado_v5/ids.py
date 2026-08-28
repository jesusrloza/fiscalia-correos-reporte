"""ID de árbol ordenable (segmentos con cero a la izquierda)."""
from __future__ import annotations


def _clave_unidad(valor: str | None) -> str:
    return (valor or "").strip().lower()


def asignar_ids_arbol(filas: list[dict]) -> list[dict]:
    """Asigna ID 01 / 01.01 / 01.01.01 / 01.01.01.01 según campos llenos.

    La región incrementa el contador del nivel de la fila para hermanas
    regionales (mismo nombre, distinta región) bajo el mismo padre.
    """
    n_ur = n_ue = n_ui = n_uf = 0
    prev_ur = prev_ue = prev_ui = prev_uf = prev_region = ""
    out = []
    for fila in filas:
        ur = _clave_unidad(fila.get("unidad_responsable"))
        ue = _clave_unidad(fila.get("unidad_ejecutora"))
        ui = _clave_unidad(fila.get("unidad_informante"))
        uf = _clave_unidad(fila.get("unidad_final"))
        region = _clave_unidad(fila.get("region"))

        if ur != prev_ur:
            n_ur += 1
            n_ue = n_ui = n_uf = 0
            prev_ur, prev_ue, prev_ui, prev_uf = ur, "", "", ""
        if ue != prev_ue:
            n_ue += 1
            n_ui = n_uf = 0
            prev_ue, prev_ui, prev_uf = ue, "", ""
        elif ue and not ui and region != prev_region:
            n_ue += 1
            n_ui = n_uf = 0
        if ui != prev_ui:
            n_ui += 1
            n_uf = 0
            prev_ui, prev_uf = ui, ""
        elif ui and not uf and region != prev_region:
            n_ui += 1
            n_uf = 0
        if uf != prev_uf:
            n_uf += 1
            prev_uf = uf
        elif uf and region != prev_region:
            n_uf += 1

        prev_region = region

        if not ue:
            ident = f"{n_ur:02d}"
        elif not ui:
            ident = f"{n_ur:02d}.{n_ue:02d}"
        elif not uf:
            ident = f"{n_ur:02d}.{n_ue:02d}.{n_ui:02d}"
        else:
            ident = f"{n_ur:02d}.{n_ue:02d}.{n_ui:02d}.{n_uf:02d}"

        nueva = dict(fila)
        nueva["id"] = ident
        out.append(nueva)
    return _desambiguar_ids(out)


def _desambiguar_ids(filas: list[dict]) -> list[dict]:
    """Sufijo numérico extra si dos renglones cayeron en el mismo ID."""
    vistos: dict[str, int] = {}
    for fila in filas:
        ident = fila["id"]
        vistos[ident] = vistos.get(ident, 0) + 1
        if vistos[ident] > 1:
            fila["id"] = f"{ident}~{vistos[ident]:02d}"
    return filas
