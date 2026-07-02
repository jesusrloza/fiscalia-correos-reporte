"""Clasificación de personal en la triada investigadora."""


def clasificar_triada(puesto: str, patrones: dict, exclusiones: list[str]) -> str | None:
    if not isinstance(puesto, str):
        return None
    puesto_upper = puesto.upper()
    for excl in exclusiones:
        if excl.upper() in puesto_upper:
            return None
    for tipo, lista in patrones.items():
        for patron in lista:
            if patron.upper() in puesto_upper:
                return tipo
    return None
