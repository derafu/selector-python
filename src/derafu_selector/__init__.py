"""
Lectura y escritura en diccionarios mediante selectores.

Uso: ``from derafu_selector import selector``. La sintaxis de los selectores
está en el docstring de ``derafu_selector.selector``.
"""

from derafu_selector.selector import (
    NoAsignableError,
    NoEsDiccionarioError,
    NoIterableError,
    OperadorNoSoportadoError,
    dictionary_read_case_insensitive,
    selector,
)

__all__ = [
    'NoAsignableError',
    'NoEsDiccionarioError',
    'NoIterableError',
    'OperadorNoSoportadoError',
    'dictionary_read_case_insensitive',
    'selector',
]
