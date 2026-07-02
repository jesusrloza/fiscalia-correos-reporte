"""Normalización de texto para comparaciones."""
from unidecode import unidecode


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
