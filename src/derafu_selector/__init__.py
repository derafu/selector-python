"""
Read and write dictionaries using selectors.

Usage: ``from derafu_selector import selector``. The selector syntax is
described in the docstring of ``derafu_selector.selector``.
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
