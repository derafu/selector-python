"""
Descripción de tipos de jsonpath (0.82.x), que no trae tipos.

Sólo se describe la función que usa la librería.
"""

from typing import Any, Literal

def jsonpath(
    obj: object,
    expr: str,
    result_type: Literal['VALUE', 'IPATH', 'PATH'] = 'VALUE',
    debug: int = 0,
    use_eval: bool = True,
) -> list[Any] | Literal[False]:
    """
    Recorre un objeto JSON con una expresión JSONPath.

    :param obj: Objeto (diccionarios y listas) que se recorre.
    :param expr: Expresión JSONPath, por ejemplo ``$.a.b``.
    :param result_type: Entregar valores (``VALUE``) o rutas.
    :param debug: Nivel de depuración.
    :param use_eval: Permite filtros con ``eval``.
    :return: Lista con los resultados, o ``False`` si no hay coincidencias.
    """
