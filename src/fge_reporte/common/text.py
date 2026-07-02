"""Normalización de texto para comparaciones."""
from datetime import datetime

from unidecode import unidecode

_MESES_ES = (
    "", "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


def formatear_fecha_es(fecha: datetime) -> str:
    """Formatea una fecha como '02 de julio de 2026' sin depender del locale del sistema."""
    return f"{fecha.day:02d} de {_MESES_ES[fecha.month]} de {fecha.year}"


def normalizar_nombre(nombre: str) -> str:
    """Normaliza un nombre: mayúsculas, sin acentos, espacios simples."""
    if not isinstance(nombre, str):
        return ""
    nombre = unidecode(nombre)
    nombre = nombre.upper().strip()
    return " ".join(nombre.split())


def normalizar_token(texto: str) -> str:
    """Normaliza texto para comparar con local-part de correo."""
    if not isinstance(texto, str):
        return ""
    texto = unidecode(texto).lower().strip()
    for ch in " -_/":
        texto = texto.replace(ch, "")
    return texto
