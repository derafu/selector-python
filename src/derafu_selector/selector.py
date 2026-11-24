"""
Lectura y escritura en diccionarios mediante "selectores".

Un selector es un texto que indica qué valor leer de un diccionario (o dónde
escribirlo). Formas soportadas en la lectura:

- Llave simple y anidada: ``a``, ``a.b.c``.
- Elemento de una lista: ``lista[1]``.
- Elemento de una lista de diccionarios según otra llave:
  ``lista[llave=valor:llave_resultado]``.
- Textos literales entre comillas y concatenación: ``"Total: "(a.b)``.
- Alternativas (el primer valor no vacío): ``a||b||"por defecto"``.
- IF ternario: ``((a) = "x" ? (b) : (c))``. Operadores: ``=``, ``==``,
  ``!=``, ``<>``, ``>``, ``>=``, ``<``, ``<=``, ``contains``, ``length`` e
  ``is`` (``"None"`` o ``"not None"``).
- Consultas JSONPath (``$.a.b``) y JMESPath (``jmespath:a.b``).
"""

import operator
import re
from collections.abc import Callable, Iterable, Mapping, MutableMapping
from dataclasses import dataclass
from typing import Literal, TypeIs

import jmespath
from jsonpath import jsonpath

# -----------------------------------------------------------------------------
# Excepciones
# -----------------------------------------------------------------------------


class OperadorNoSoportadoError(ValueError):
    """Operador de un IF ternario que no se puede evaluar."""

    def __init__(self, operador: str) -> None:
        """
        Crea el error con el operador recibido.

        :param operador: Operador del IF ternario.
        """
        super().__init__(f'Operador no soportado: {operador}')


class NoEsDiccionarioError(AttributeError):
    """
    Se intentó leer o crear una llave en un valor que no es un diccionario.

    Es el ``AttributeError`` que se lanzaba antes al llamar ``.get()`` o
    ``.setdefault()`` sobre ese valor.
    """

    def __init__(self, valor: object) -> None:
        """
        Crea el error con el valor que no es diccionario.

        :param valor: Valor recibido.
        """
        super().__init__(f"'{type(valor).__name__}' no es un diccionario")


class NoAsignableError(TypeError):
    """
    Se intentó asignar una llave en un valor que no es un diccionario.

    Es el ``TypeError`` que se lanzaba antes al asignar sobre ese valor.
    """

    def __init__(self, valor: object) -> None:
        """
        Crea el error con el valor que no es diccionario.

        :param valor: Valor recibido.
        """
        super().__init__(
            f"'{type(valor).__name__}' no permite asignar una llave"
        )


class NoIterableError(TypeError):
    """
    Se esperaba una lista y el valor no se puede recorrer.

    Es el ``TypeError`` que se lanzaba antes al recorrer ese valor.
    """

    def __init__(self, valor: object) -> None:
        """
        Crea el error con el valor que no se puede recorrer.

        :param valor: Valor recibido.
        """
        super().__init__(f"'{type(valor).__name__}' no se puede recorrer")


# -----------------------------------------------------------------------------
# Partes de un selector
# -----------------------------------------------------------------------------


@dataclass(frozen=True)
class _Texto:
    """Texto literal (entre comillas) de un selector."""

    value: str


@dataclass(frozen=True)
class _Selector:
    """Selector entre paréntesis; ``tipo`` es ``if`` si es un IF ternario."""

    selector_id: str
    tipo: Literal['selector', 'if']


@dataclass(frozen=True)
class _OperadorO:
    """Operador ``||`` entre partes del selector."""


type _Parte = _Texto | _Selector | _OperadorO

# comparaciones de un IF ternario, que se hacen entre textos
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
# Ayudas de tipos
# -----------------------------------------------------------------------------


def _es_dict(valor: object) -> TypeIs[dict[object, object]]:
    """
    Indica si un valor es un ``dict``.

    :param valor: Valor a revisar.
    :return: True si es un ``dict``.
    :rtype: bool
    """
    return isinstance(valor, dict)


def _es_mapeo(valor: object) -> TypeIs[Mapping[object, object]]:
    """
    Indica si un valor es un diccionario (o un mapeo) que se puede leer.

    :param valor: Valor a revisar.
    :return: True si es un ``Mapping``.
    :rtype: bool
    """
    return isinstance(valor, Mapping)


def _es_mapeo_modificable(
    valor: object,
) -> TypeIs[MutableMapping[object, object]]:
    """
    Indica si un valor es un diccionario (o un mapeo) que se puede modificar.

    :param valor: Valor a revisar.
    :return: True si es un ``MutableMapping``.
    :rtype: bool
    """
    return isinstance(valor, MutableMapping)


def _es_lista(valor: object) -> TypeIs[list[object]]:
    """
    Indica si un valor es una lista.

    :param valor: Valor a revisar.
    :return: True si es una ``list``.
    :rtype: bool
    """
    return isinstance(valor, list)


def _es_iterable(valor: object) -> TypeIs[Iterable[object]]:
    """
    Indica si un valor se puede recorrer.

    :param valor: Valor a revisar.
    :return: True si es un ``Iterable``.
    :rtype: bool
    """
    return isinstance(valor, Iterable)


def _get(diccionario: object, llave: str, defecto: object = None) -> object:
    """
    Lee una llave de un diccionario, como ``dict.get()``.

    :param diccionario: Diccionario de donde se lee.
    :param llave: Llave a leer.
    :param defecto: Valor si la llave no existe.
    :return: Valor de la llave o ``defecto``.
    :raises NoEsDiccionarioError: Si ``diccionario`` no es un diccionario.
    """
    if not _es_mapeo(diccionario):
        raise NoEsDiccionarioError(diccionario)
    return diccionario.get(llave, defecto)


# -----------------------------------------------------------------------------
# Funciones públicas
# -----------------------------------------------------------------------------


def dictionary_read_case_insensitive[V](
    dictionary: Mapping[str, V], key: str
) -> V | None:
    """
    Lee una llave de un diccionario sin distinguir mayúsculas y minúsculas.

    :param dictionary: Diccionario de donde se lee.
    :param key: Llave a buscar.
    :return: Valor de la llave, o None si no existe. Si hay varias llaves que
        sólo difieren en mayúsculas, gana la última.
    """
    _dictionary = {k.lower(): v for k, v in dictionary.items()}
    return _dictionary.get(key.lower())


def selector(
    dictionary: object,
    selector_id: str | None,
    value: object = None,
    force_write: bool = False,
    debug: bool = False,
) -> object:
    """
    Lee o escribe en un diccionario usando un selector.

    Si se entrega ``value`` (o ``force_write``) se escribe; si no, se lee.

    :param dictionary: Diccionario donde se lee o escribe. Para escribir debe
        ser un diccionario modificable.
    :param selector_id: Selector (ver el docstring del módulo). Si es None se
        entrega None sin hacer nada.
    :param value: Valor a escribir. Si es None se lee.
    :param force_write: Escribir aunque ``value`` sea None.
    :param debug: Lanzar las excepciones en vez de entregar None (lectura) o
        False (escritura).
    :return: En una lectura, el valor leído (de cualquier tipo, como en un
        JSON). En una escritura, True si se escribió y False si no.
    """
    # sin selector se entrega None: puede venir de una configuración o de un
    # valor por defecto que sea None
    if selector_id is None:
        return None
    # si hay un valor, es una escritura en el diccionario
    if value is not None or force_write:
        try:
            _selector_write(dictionary, selector_id, value)
        # cualquier error (de los datos, de JSONPath o JMESPath) significa que
        # no se pudo escribir: es el contrato de la función sin debug
        except Exception:
            if debug:
                raise
            return False
        return True
    # si no hay un valor, y no se forzó escribir, es una lectura
    try:
        return _selector_read_all(dictionary, selector_id)
    # cualquier error significa que no se pudo leer: es el contrato de la
    # función sin debug
    except Exception:
        if debug:
            raise
        return None


# -----------------------------------------------------------------------------
# Funciones internas
# -----------------------------------------------------------------------------


def _selector_write(
    dictionary: object, selector_id: str, value: object
) -> None:
    """
    Escribe un valor en la ruta de llaves de un selector (``a.b.c``).

    Las llaves intermedias que no existen se crean como diccionarios.

    :param dictionary: Diccionario donde se escribe.
    :param selector_id: Ruta de llaves separadas por punto.
    :param value: Valor a escribir.
    :raises NoEsDiccionarioError: Si un valor intermedio no es diccionario.
    :raises NoAsignableError: Si donde se asigna no es un diccionario.
    """
    parts = selector_id.split('.')
    n_parts = len(parts)
    destino = dictionary
    for i, part in enumerate(parts):
        if i == n_parts - 1:
            if not _es_mapeo_modificable(destino):
                raise NoAsignableError(destino)
            destino[part] = value
        else:
            # si la llave no existe, se crea un nuevo diccionario en ella
            if not _es_mapeo_modificable(destino):
                raise NoEsDiccionarioError(destino)
            destino = destino.setdefault(part, {})


def _selector_read_all(dictionary: object, selector_id: str) -> object:
    """
    Lee un selector que puede tener textos, varios selectores y ``||``.

    :param dictionary: Diccionario de donde se lee.
    :param selector_id: Selector completo.
    :return: Valor leído. Con ``||`` se entrega el primer valor no vacío.
    """
    # envolver el selector en paréntesis si no comienza con uno
    if not selector_id.startswith('(') and not selector_id.startswith('"'):
        selector_id = '(' + selector_id + ')'
    parts = _selector_id_get_parts(selector_id)
    # si sólo hay una parte y no es un operador OR, se entrega su valor
    if len(parts) == 1:
        part = parts[0]
        if isinstance(part, _Selector):
            if part.tipo == 'if' or '||' not in part.selector_id:
                return _selector_read(dictionary, part.selector_id)
        elif isinstance(part, _Texto):
            return part.value
    # procesar varias partes o la presencia de un operador OR
    final_value: object = None
    for part in parts:
        if isinstance(part, _Texto):
            final_value = _concatenate_values(final_value, part.value)
        elif isinstance(part, _Selector):
            # se buscan posibles operadores OR y se procesan
            value: object = None
            or_value_found = False
            for sub_selector in part.selector_id.split('||'):
                value = _selector_read(dictionary, sub_selector)
                if value not in (None, ''):
                    final_value = _concatenate_values(final_value, value)
                    or_value_found = True
                    break
            # si no se encontró un valor válido se usa el último valor
            # encontrado, que podría ser None o ''
            if not or_value_found:
                # en un OR sin valor el resultado del OR siempre es None
                if '||' in part.selector_id:
                    value = None
                final_value = _concatenate_values(final_value, value)
        elif final_value is not None:
            # operador OR entre partes: si ya hay valor, no se sigue
            break
    return final_value


def _concatenate_values(current_value: object, new_value: object) -> object:
    """
    Concatena un valor al resultado acumulado.

    :param current_value: Resultado acumulado (None si aún no hay).
    :param new_value: Valor a agregar.
    :return: ``new_value`` si no había resultado; si no, ambos como texto.
    """
    if current_value is None:
        return new_value
    return str(current_value) + str(new_value)


def _selector_id_get_parts(selector_id: str) -> list[_Parte]:
    """
    Separa un selector en textos, selectores entre paréntesis y ``||``.

    :param selector_id: Selector completo.
    :return: Partes del selector en orden.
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
    Lee un selector simple, de lista, dependiente, IF, JSONPath o JMESPath.

    :param dictionary: Diccionario (o valor) de donde se lee.
    :param selector_id: Selector sin concatenaciones.
    :return: Valor leído, o None si no existe o el selector no es válido.
    """
    selector_id = selector_id.strip()
    if not selector_id:
        return dictionary
    # selector mal formado (no puede terminar con punto)
    if selector_id.endswith('.'):
        return None
    # texto literal: se entrega sin comillas
    if selector_id.startswith('"') and selector_id.endswith('"'):
        return selector_id.strip('"')
    return _selector_read_tipo(dictionary, selector_id)


def _selector_read_tipo(dictionary: object, selector_id: str) -> object:
    """
    Reconoce el tipo de un selector y lo lee.

    :param dictionary: Diccionario (o valor) de donde se lee.
    :param selector_id: Selector sin concatenaciones ni textos literales.
    :return: Valor leído, o None si el selector no es de ningún tipo.
    """
    part, _, next_id = selector_id.partition('.')
    resultado: object = None
    # selector simple: valor directo de una llave
    if match := re.fullmatch(r'^(\w+)$', part):
        resultado = _selector_read_simple(dictionary, match.group(1), next_id)
    # selector dependiente: valor en una lista de diccionarios según otra
    # llave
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
    # selector de lista: elemento de una lista en una llave
    elif match := re.fullmatch(r'^(\w+)\[(\d+)\]$', part):
        llave, indice = match.groups()
        resultado = _selector_read_array(dictionary, llave, indice, next_id)
    # IF ternario
    elif match := re.fullmatch(
        r'\((.+?)\)\s*(\S+)\s*\"(.*?)\"\s*\?\s*\((.+?)\)\s*:\s*\((.+?)\)',
        selector_id,
    ):
        condicion, operador, valor, si_verdadero, si_falso = match.groups()
        resultado = _selector_read_if(
            dictionary, condicion, operador, valor, si_verdadero, si_falso
        )
    # expresión JSONPath
    elif selector_id.startswith('$.'):
        resultado = _selector_read_jsonpath(dictionary, selector_id)
    # expresión JMESPath
    elif selector_id.startswith('jmespath:'):
        resultado = _selector_read_jmespath(dictionary, selector_id)
    # si no es de ningún tipo, no se logró procesar el selector solicitado
    return resultado


def _seguir_leyendo(value: object, next_id: str) -> object:
    """
    Sigue leyendo dentro de un valor si es diccionario y queda selector.

    :param value: Valor leído en el nivel actual.
    :param next_id: Resto del selector.
    :return: Valor final.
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
    Lee una llave y, si corresponde, sigue con el resto del selector.

    :param dictionary: Diccionario de donde se lee.
    :param key: Llave a leer.
    :param next_id: Resto del selector.
    :return: Valor leído.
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
    Lee ``dependent_key`` del primer elemento con ``required_key`` igual.

    :param dictionary: Diccionario de donde se lee.
    :param dictionary_key: Llave con la lista de diccionarios.
    :param required_key: Llave que se compara en cada elemento.
    :param required_value: Valor buscado (se compara como texto).
    :param dependent_key: Llave a leer del elemento encontrado.
    :param next_id: Resto del selector.
    :return: Valor leído, o None si ningún elemento cumple.
    :raises NoIterableError: Si la llave no tiene una lista.
    """
    array_list = _get(dictionary, dictionary_key, [])
    if not _es_iterable(array_list):
        raise NoIterableError(array_list)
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
    Lee un elemento de una lista y, si corresponde, sigue con el selector.

    :param dictionary: Diccionario de donde se lee.
    :param array_key: Llave con la lista.
    :param array_index: Índice del elemento (como texto).
    :param next_id: Resto del selector.
    :return: Valor leído, o None si no hay lista o el índice no existe.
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
    Lee un IF ternario: evalúa la condición y lee uno de los dos selectores.

    :param dictionary: Diccionario de donde se lee.
    :param condition_selector: Selector del valor de la condición.
    :param operador: Operador de la condición.
    :param value: Valor con que se compara.
    :param true_selector: Selector que se lee si la condición se cumple.
    :param false_selector: Selector que se lee si no se cumple.
    :return: Valor leído, o None si la condición no se pudo evaluar.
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
    Evalúa la condición de un IF ternario.

    Las comparaciones (``=``, ``>``, etc.) se hacen entre textos.

    :param value_a: Valor leído con el selector de la condición.
    :param operador: Operador.
    :param value_b: Valor con que se compara.
    :return: Resultado de la condición.
    :rtype: bool
    :raises OperadorNoSoportadoError: Si el operador no existe, o si no se
        puede aplicar al valor (``length`` sobre algo que no es lista ni
        texto, o ``is`` con algo distinto de ``None`` o ``not None``).
    :raises ValueError: Si ``length`` recibe un largo que no es número.
    """
    comparacion = _COMPARACIONES.get(operador)
    if comparacion is not None:
        return comparacion(str(value_a), str(value_b))
    # contiene (para listas y textos)
    if operador == 'contains':
        if _es_lista(value_a):
            return value_b in [str(item) for item in value_a]
        return value_b in str(value_a)
    # largo (para textos y listas)
    if operador == 'length' and (
        _es_lista(value_a) or isinstance(value_a, str)
    ):
        return len(value_a) == int(value_b)
    # operador "es algo": "None" o "not None"
    if operador == 'is' and value_b in {'None', 'not None'}:
        return (value_a is None) == (value_b == 'None')
    # operador no soportado (o no aplicable al valor)
    raise OperadorNoSoportadoError(operador)


def _selector_read_jsonpath(dictionary: object, query: str) -> object:
    """
    Lee una expresión JSONPath (``$.a.b``).

    :param dictionary: Diccionario de donde se lee.
    :param query: Expresión JSONPath.
    :return: Valor leído; si hay un solo resultado, ese valor; si no hay
        resultados, None.
    """
    result = jsonpath(dictionary, query)
    # jsonpath entrega False si no encuentra coincidencias
    if result is False:
        return None
    # una lista con un solo elemento se entrega como ese elemento
    if len(result) == 1:
        return result[0]
    return result


def _selector_read_jmespath(dictionary: object, query: str) -> object:
    """
    Lee una expresión JMESPath (``jmespath:a.b``).

    :param dictionary: Diccionario de donde se lee.
    :param query: Expresión con el prefijo ``jmespath:``.
    :return: Valor leído; si hay un solo resultado, ese valor; si no hay
        resultados, None.
    """
    resultado: object = jmespath.search(
        query.replace('jmespath:', '', 1), dictionary
    )
    if resultado is None or (_es_lista(resultado) and not resultado):
        return None
    if _es_lista(resultado) and len(resultado) == 1:
        return resultado[0]
    return resultado
