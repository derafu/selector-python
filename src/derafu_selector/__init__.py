"""
Read and write dictionaries using selectors.

Usage: ``from derafu_selector import selector``. The selector syntax is
described in the docstring of ``derafu_selector.selector``.
"""

from derafu_selector.selector import (
    NotADictionaryError,
    NotAssignableError,
    NotIterableError,
    UnsupportedOperatorError,
    dictionary_read_case_insensitive,
    selector,
)

__all__ = [
    'NotADictionaryError',
    'NotAssignableError',
    'NotIterableError',
    'UnsupportedOperatorError',
    'dictionary_read_case_insensitive',
    'selector',
]
