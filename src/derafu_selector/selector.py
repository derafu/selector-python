"""
Read and write dictionaries using "selectors".

A selector is a string that says which value to read from a dictionary (or
where to write it). Forms supported when reading:

- Simple and nested key: ``a``, ``a.b.c``.
- Element of a list: ``list[1]``.
- Element of a list of dictionaries matched by another key:
  ``list[key=value:result_key]``.
- Quoted literal strings and concatenation: ``"Total: "(a.b)``.
- Alternatives (the first non-empty value): ``a||b||"default"``.
- Ternary IF: ``((a) = "x" ? (b) : (c))``. Operators: ``=``, ``==``,
  ``!=``, ``<>``, ``>``, ``>=``, ``<``, ``<=``, ``contains``, ``length``
  and ``is`` (``"None"`` or ``"not None"``).
- JSONPath (``$.a.b``) and JMESPath (``jmespath:a.b``) queries.
"""

import operator
import re
from collections.abc import Callable, Iterable, Mapping, MutableMapping
from dataclasses import dataclass
from typing import Literal, TypeIs

import jmespath
from jsonpath import jsonpath

# -----------------------------------------------------------------------------
# Exceptions
# -----------------------------------------------------------------------------


class UnsupportedOperatorError(ValueError):

    """Ternary IF operator that cannot be evaluated."""

    def __init__(self, operator_name: str) -> None:
        """
        Create the error with the given operator.

        :param operator_name: Operator of the ternary IF.
        """
        super().__init__(f'Unsupported operator: {operator_name}')


class NotADictionaryError(AttributeError):

    """
    A key was read or created on a value that is not a dictionary.

    It is the ``AttributeError`` previously raised when calling ``.get()``
    or ``.setdefault()`` on that value.
    """

    def __init__(self, value: object) -> None:
        """
        Create the error with the value that is not a dictionary.

        :param value: Value received.
        """
        super().__init__(
            f"'{type(value).__name__}' object is not a dictionary"
        )


class NotAssignableError(TypeError):

    """
    A key was assigned on a value that is not a dictionary.

    It is the ``TypeError`` previously raised when assigning on that value.
    """

    def __init__(self, value: object) -> None:
        """
        Create the error with the value that is not a dictionary.

        :param value: Value received.
        """
        super().__init__(
            f"'{type(value).__name__}' object does not support key assignment"
        )


class NotIterableError(TypeError):

    """
    A list was expected and the value cannot be iterated.

    It is the ``TypeError`` previously raised when iterating that value.
    """

    def __init__(self, value: object) -> None:
        """
        Create the error with the value that cannot be iterated.

        :param value: Value received.
        """
        super().__init__(f"'{type(value).__name__}' object is not iterable")


# -----------------------------------------------------------------------------
# Selector parts
# -----------------------------------------------------------------------------


@dataclass(frozen=True)
class _Texto:

    """Literal (quoted) string of a selector."""

    value: str


@dataclass(frozen=True)
class _Selector:

    """Selector in parentheses; ``tipo`` is ``if`` for a ternary IF."""

    selector_id: str
    tipo: Literal['selector', 'if']


@dataclass(frozen=True)
class _OperadorO:

    """``||`` operator between selector parts."""


type _Parte = _Texto | _Selector | _OperadorO

# ternary IF comparisons, which are done between strings
_COMPARACIONES: dict[str, Callable[[str, str], bool]] = {
    '=': operator.eq,
    '==': operator.eq,
    '!=': operator.ne,
    '<>': operator.ne,
    '>': operator.gt,
    '>=': operator.ge,
    '<': operator.lt,
    '<=': operator.le,
}

# -----------------------------------------------------------------------------
# Type helpers
# -----------------------------------------------------------------------------


def _es_dict(valor: object) -> TypeIs[dict[object, object]]:
    """
    Tell whether a value is a ``dict``.

    :param valor: Value to check.
    :return: True if it is a ``dict``.
    :rtype: bool
    """
    return isinstance(valor, dict)


def _es_mapeo(valor: object) -> TypeIs[Mapping[object, object]]:
    """
    Tell whether a value is a dictionary (or a mapping) that can be read.

    :param valor: Value to check.
    :return: True if it is a ``Mapping``.
    :rtype: bool
    """
    return isinstance(valor, Mapping)


def _es_mapeo_modificable(
    valor: object,
) -> TypeIs[MutableMapping[object, object]]:
    """
    Tell whether a value is a dictionary (or a mapping) that can be changed.

    :param valor: Value to check.
    :return: True if it is a ``MutableMapping``.
    :rtype: bool
    """
    return isinstance(valor, MutableMapping)


def _es_lista(valor: object) -> TypeIs[list[object]]:
    """
    Tell whether a value is a list.

    :param valor: Value to check.
    :return: True if it is a ``list``.
    :rtype: bool
    """
    return isinstance(valor, list)


def _es_iterable(valor: object) -> TypeIs[Iterable[object]]:
    """
    Tell whether a value can be iterated.

    :param valor: Value to check.
    :return: True if it is an ``Iterable``.
    :rtype: bool
    """
    return isinstance(valor, Iterable)


def _get(diccionario: object, llave: str, defecto: object = None) -> object:
    """
    Read a key from a dictionary, like ``dict.get()``.

    :param diccionario: Dictionary to read from.
    :param llave: Key to read.
    :param defecto: Value returned if the key does not exist.
    :return: Value of the key or ``defecto``.
    :raises NotADictionaryError: If ``diccionario`` is not a dictionary.
    """
    if not _es_mapeo(diccionario):
        raise NotADictionaryError(diccionario)
    return diccionario.get(llave, defecto)


# -----------------------------------------------------------------------------
# Public functions
# -----------------------------------------------------------------------------


def dictionary_read_case_insensitive[V](
    dictionary: Mapping[str, V], key: str
) -> V | None:
    """
    Read a key from a dictionary, ignoring upper and lower case.

    :param dictionary: Dictionary to read from.
    :param key: Key to look for.
    :return: Value of the key, or None if it does not exist. If several keys
        differ only in case, the last one wins.
    """
    lowered = {k.lower(): v for k, v in dictionary.items()}
    return lowered.get(key.lower())


def selector(
    dictionary: object,
    selector_id: str | None,
    value: object = None,
    *,
    force_write: bool = False,
    debug: bool = False,
) -> object:
    """
    Read from or write to a dictionary using a selector.

    If ``value`` (or ``force_write``) is given, it writes; otherwise, it
    reads.

    :param dictionary: Dictionary to read from or write to. To write, it must
        be a mutable dictionary.
    :param selector_id: Selector (see the module docstring). If None, None is
        returned and nothing is done.
    :param value: Value to write. If None, it reads.
    :param force_write: Write even if ``value`` is None (keyword-only).
    :param debug: Raise the exceptions instead of returning None (read) or
        False (write) (keyword-only).
    :return: When reading, the value read (of any type, as in a JSON). When
        writing, True if it was written and False if not.
    """
    # without a selector, None is returned: it can come from a configuration
    # or from a default value that is None
    if selector_id is None:
        return None
    # if there is a value, it is a write to the dictionary
    if value is not None or force_write:
        try:
            _selector_write(dictionary, selector_id, value)
        # any error (from the data, JSONPath or JMESPath) means that it could
        # not be written: this is the function's contract without debug
        except Exception:
            if debug:
                raise
            return False
        return True
    # if there is no value, and writing was not forced, it is a read
    try:
        return _selector_read_all(dictionary, selector_id)
    # any error means that it could not be read: this is the function's
    # contract without debug
    except Exception:
        if debug:
            raise
        return None


# -----------------------------------------------------------------------------
# Internal functions
# -----------------------------------------------------------------------------


def _selector_write(
    dictionary: object, selector_id: str, value: object
) -> None:
    """
    Write a value at the key path of a selector (``a.b.c``).

    Intermediate keys that do not exist are created as dictionaries.

    :param dictionary: Dictionary to write to.
    :param selector_id: Path of keys separated by dots.
    :param value: Value to write.
    :raises NotADictionaryError: If an intermediate value is not a
        dictionary.
    :raises NotAssignableError: If the assignment target is not a dictionary.
    """
    parts = selector_id.split('.')
    n_parts = len(parts)
    destino = dictionary
    for i, part in enumerate(parts):
        if i == n_parts - 1:
            if not _es_mapeo_modificable(destino):
                raise NotAssignableError(destino)
            destino[part] = value
        else:
            # if the key does not exist, a new dictionary is created in it
            if not _es_mapeo_modificable(destino):
                raise NotADictionaryError(destino)
            destino = destino.setdefault(part, {})


def _selector_read_all(dictionary: object, selector_id: str) -> object:
    """
    Read a selector that may have strings, several selectors and ``||``.

    :param dictionary: Dictionary to read from.
    :param selector_id: Full selector.
    :return: Value read. With ``||``, the first non-empty value is returned.
    """
    # wrap the selector in parentheses if it does not start with one
    if not selector_id.startswith('(') and not selector_id.startswith('"'):
        selector_id = '(' + selector_id + ')'
    parts = _selector_id_get_parts(selector_id)
    # if there is only one part and it is not an OR operator, return its value
    if len(parts) == 1:
        part = parts[0]
        if isinstance(part, _Selector):
            if part.tipo == 'if' or '||' not in part.selector_id:
                return _selector_read(dictionary, part.selector_id)
        elif isinstance(part, _Texto):
            return part.value
    # process several parts or the presence of an OR operator
    final_value: object = None
    for part in parts:
        if isinstance(part, _Texto):
            final_value = _concatenate_values(final_value, part.value)
        elif isinstance(part, _Selector):
            # look for possible OR operators and process them
            value: object = None
            or_value_found = False
            for sub_selector in part.selector_id.split('||'):
                value = _selector_read(dictionary, sub_selector)
                if value not in (None, ''):
                    final_value = _concatenate_values(final_value, value)
                    or_value_found = True
                    break
            # if no valid value was found, the last value found is used,
            # which could be None or ''
            if not or_value_found:
                # in an OR without a value the OR result is always None
                if '||' in part.selector_id:
                    value = None
                final_value = _concatenate_values(final_value, value)
        elif final_value is not None:
            # OR operator between parts: if there is already a value, stop
            break
    return final_value


def _concatenate_values(current_value: object, new_value: object) -> object:
    """
    Append a value to the accumulated result.

    :param current_value: Accumulated result (None if there is none yet).
    :param new_value: Value to append.
    :return: ``new_value`` if there was no result; otherwise, both as a
        string.
    """
    if current_value is None:
        return new_value
    return str(current_value) + str(new_value)


def _selector_id_get_parts(selector_id: str) -> list[_Parte]:
    """
    Split a selector into strings, selectors in parentheses and ``||``.

    :param selector_id: Full selector.
    :return: Parts of the selector, in order.
    :rtype: list
    """
    values: list[_Parte] = []
    start_index = 0
    in_selector = False
    in_string = False
    depth = 0
    for index, char in enumerate(selector_id):
        if char == '(' and not in_string:
            depth += 1
            if not in_selector:
                in_selector = True
                start_index = index
        elif char == ')' and not in_string:
            depth -= 1
            if in_selector and depth == 0:
                in_selector = False
                sub_id = selector_id[start_index + 1 : index]
                values.append(
                    _Selector(sub_id, 'if' if '?' in sub_id else 'selector')
                )
                start_index = index + 1
        elif char == '"' and not in_selector:
            in_string = not in_string
            if not in_string:
                values.append(_Texto(selector_id[start_index + 1 : index]))
                start_index = index + 1
        elif (
            char == '|'
            and index < len(selector_id) - 1
            and selector_id[index + 1] == '|'
            and not in_string
            and not in_selector
            and depth == 0
        ):
            values.append(_OperadorO())
            start_index = index + 2
    return values


def _selector_read(dictionary: object, selector_id: str) -> object:
    """
    Read a simple, list, dependent, IF, JSONPath or JMESPath selector.

    :param dictionary: Dictionary (or value) to read from.
    :param selector_id: Selector without concatenations.
    :return: Value read, or None if it does not exist or the selector is not
        valid.
    """
    selector_id = selector_id.strip()
    if not selector_id:
        return dictionary
    # malformed selector (it cannot end with a dot)
    if selector_id.endswith('.'):
        return None
    # literal string: returned without quotes
    if selector_id.startswith('"') and selector_id.endswith('"'):
        return selector_id.strip('"')
    return _selector_read_tipo(dictionary, selector_id)


def _selector_read_tipo(dictionary: object, selector_id: str) -> object:
    """
    Detect the type of a selector and read it.

    :param dictionary: Dictionary (or value) to read from.
    :param selector_id: Selector without concatenations or literal strings.
    :return: Value read, or None if the selector matches no type.
    """
    part, _, next_id = selector_id.partition('.')
    resultado: object = None
    # simple selector: value of a key
    if match := re.fullmatch(r'^(\w+)$', part):
        resultado = _selector_read_simple(dictionary, match.group(1), next_id)
    # dependent selector: value in a list of dictionaries matched by another
    # key
    elif match := re.fullmatch(r'^(\w+)\[(\w+)=([\w\s\-]+):(\w+)\]$', part):
        llave, llave_requerida, valor_requerido, llave_dependiente = (
            match.groups()
        )
        resultado = _selector_read_dependent(
            dictionary,
            llave,
            llave_requerida,
            valor_requerido,
            llave_dependiente,
            next_id,
        )
    # list selector: element of a list in a key
    elif match := re.fullmatch(r'^(\w+)\[(\d+)\]$', part):
        llave, indice = match.groups()
        resultado = _selector_read_array(dictionary, llave, indice, next_id)
    # ternary IF
    elif match := re.fullmatch(
        r'\((.+?)\)\s*(\S+)\s*\"(.*?)\"\s*\?\s*\((.+?)\)\s*:\s*\((.+?)\)',
        selector_id,
    ):
        condicion, operador, valor, si_verdadero, si_falso = match.groups()
        resultado = _selector_read_if(
            dictionary, condicion, operador, valor, si_verdadero, si_falso
        )
    # JSONPath expression
    elif selector_id.startswith('$.'):
        resultado = _selector_read_jsonpath(dictionary, selector_id)
    # JMESPath expression
    elif selector_id.startswith('jmespath:'):
        resultado = _selector_read_jmespath(dictionary, selector_id)
    # if it matches no type, the requested selector could not be processed
    return resultado


def _seguir_leyendo(value: object, next_id: str) -> object:
    """
    Keep reading inside a value if it is a dictionary and selector remains.

    :param value: Value read at the current level.
    :param next_id: Rest of the selector.
    :return: Final value.
    """
    return (
        _selector_read(value, next_id)
        if _es_dict(value) and next_id
        else value
    )


def _selector_read_simple(
    dictionary: object, key: str, next_id: str
) -> object:
    """
    Read a key and, if needed, continue with the rest of the selector.

    :param dictionary: Dictionary to read from.
    :param key: Key to read.
    :param next_id: Rest of the selector.
    :return: Value read.
    """
    return _seguir_leyendo(_get(dictionary, key), next_id)


def _selector_read_dependent(
    dictionary: object,
    dictionary_key: str,
    required_key: str,
    required_value: str,
    dependent_key: str,
    next_id: str,
) -> object:
    """
    Read ``dependent_key`` from the first element matching ``required_key``.

    :param dictionary: Dictionary to read from.
    :param dictionary_key: Key holding the list of dictionaries.
    :param required_key: Key compared in each element.
    :param required_value: Value looked for (compared as a string).
    :param dependent_key: Key read from the matching element.
    :param next_id: Rest of the selector.
    :return: Value read, or None if no element matches.
    :raises NotIterableError: If the key does not hold a list.
    """
    array_list = _get(dictionary, dictionary_key, [])
    if not _es_iterable(array_list):
        raise NotIterableError(array_list)
    for element in array_list:
        if str(_get(element, required_key)) == str(required_value) and (
            _es_mapeo(element) and dependent_key in element
        ):
            return _seguir_leyendo(element[dependent_key], next_id)
    return None


def _selector_read_array(
    dictionary: object, array_key: str, array_index: str, next_id: str
) -> object:
    """
    Read an element of a list and, if needed, continue with the selector.

    :param dictionary: Dictionary to read from.
    :param array_key: Key holding the list.
    :param array_index: Index of the element (as a string).
    :param next_id: Rest of the selector.
    :return: Value read, or None if there is no list or the index does not
        exist.
    """
    array = _get(dictionary, array_key, [])
    if _es_lista(array) and len(array) > int(array_index):
        return _seguir_leyendo(array[int(array_index)], next_id)
    return None


def _selector_read_if(
    dictionary: object,
    condition_selector: str,
    operador: str,
    value: str,
    true_selector: str,
    false_selector: str,
) -> object:
    """
    Read a ternary IF: evaluate the condition and read one of two selectors.

    :param dictionary: Dictionary to read from.
    :param condition_selector: Selector of the condition value.
    :param operador: Operator of the condition.
    :param value: Value compared against.
    :param true_selector: Selector read if the condition holds.
    :param false_selector: Selector read if it does not.
    :return: Value read, or None if the condition could not be evaluated.
    """
    condition_value = _selector_read_all(dictionary, condition_selector)
    try:
        true_or_false = _if_evaluate_condition(
            condition_value, operador.strip(), value.strip('"')
        )
    except ValueError:
        return None
    if true_or_false:
        return _selector_read_all(dictionary, true_selector)
    return _selector_read_all(dictionary, false_selector)


def _if_evaluate_condition(
    value_a: object, operador: str, value_b: str
) -> bool:
    """
    Evaluate the condition of a ternary IF.

    Comparisons (``=``, ``>``, etc.) are done between strings.

    :param value_a: Value read with the condition selector.
    :param operador: Operator.
    :param value_b: Value compared against.
    :return: Result of the condition.
    :rtype: bool
    :raises UnsupportedOperatorError: If the operator does not exist, or if
        it cannot be applied to the value (``length`` on something that is
        neither a list nor a string, or ``is`` with something other than
        ``None`` or ``not None``).
    :raises ValueError: If ``length`` receives a length that is not a number.
    """
    comparacion = _COMPARACIONES.get(operador)
    if comparacion is not None:
        return comparacion(str(value_a), str(value_b))
    # contains (for lists and strings)
    if operador == 'contains':
        if _es_lista(value_a):
            return value_b in [str(item) for item in value_a]
        return value_b in str(value_a)
    # length (for strings and lists)
    if operador == 'length' and (
        _es_lista(value_a) or isinstance(value_a, str)
    ):
        return len(value_a) == int(value_b)
    # "is" operator: "None" or "not None"
    if operador == 'is' and value_b in {'None', 'not None'}:
        return (value_a is None) == (value_b == 'None')
    # unsupported operator (or not applicable to the value)
    raise UnsupportedOperatorError(operador)


def _selector_read_jsonpath(dictionary: object, query: str) -> object:
    """
    Read a JSONPath expression (``$.a.b``).

    :param dictionary: Dictionary to read from.
    :param query: JSONPath expression.
    :return: Value read; if there is a single result, that value; if there
        are no results, None.
    """
    result = jsonpath(dictionary, query)
    # jsonpath returns False when there are no matches
    if result is False:
        return None
    # a list with a single element is returned as that element
    if len(result) == 1:
        return result[0]
    return result


def _selector_read_jmespath(dictionary: object, query: str) -> object:
    """
    Read a JMESPath expression (``jmespath:a.b``).

    :param dictionary: Dictionary to read from.
    :param query: Expression with the ``jmespath:`` prefix.
    :return: Value read; if there is a single result, that value; if there
        are no results, None.
    """
    resultado: object = jmespath.search(
        query.replace('jmespath:', '', 1), dictionary
    )
    if resultado is None or (_es_lista(resultado) and not resultado):
        return None
    if _es_lista(resultado) and len(resultado) == 1:
        return resultado[0]
    return resultado
