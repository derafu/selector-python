"""Tests for ``selector``."""

import copy
import inspect

import pytest

from derafu_selector import (
    NotADictionaryError,
    NotAssignableError,
    dictionary_read_case_insensitive,
    selector,
)

DATOS: dict[str, object] = {
    'zero': 0,
    'k_simple': 'v_simple',
    'k_nested1': {'k_nested2': 'v_nested'},
    'k_nested1p': {'k_nested2p': {'k_nested3p': 'v_nested'}},
    'array': [1, 2, 3],
    'nested_array': {'array': [1, 2, 3]},
    'mixed': [
        {'key': 10, 'value': 'hola'},
        {'key': 20, 'value': 'mundo'},
        {'key': 30, 'value': 'chao'},
    ],
    'nested_mixed': {'mixed': [{'key': 10, 'value': 'hola'}]},
    'mixed_with_childs': [{'key': 20, 'child': {'value': 'hijo'}}],
    'mixed_dash': [{'key': 'key-1', 'value': 'value-1'}],
    'selector_or': {'k1': None, 'k2': '', 'k3': 'v3', 'k4': 'v4'},
    'complex_dict': {
        'nested': {'key1': 'value1', 'key2': 2, 'key3': [1, 2, 3]},
        'list_of_dicts': [
            {'item_key': 'item_value1'},
            {'item_key': 'item_value2'},
        ],
    },
    'bool_value': True,
    'numeric_value': 42,
    'empty_string': '',
    'null_value': None,
    'false_value': False,
    'list_with_mixed_types': ['text', 123, True, None],
}

LECTURAS: dict[str, object] = {
    # without OR
    'zero': 0,
    'k_simple': 'v_simple',
    'k_nested1.k_nested2': 'v_nested',
    'k_nested1p.k_nested2p.k_nested3p': 'v_nested',
    'array[1]': 2,
    'nested_array.array': [1, 2, 3],
    'nested_array.array[2]': 3,
    'nested_array.array2[2]': None,
    'nested_array.array[0]': 1,
    'mixed[key=20:value]': 'mundo',
    'mixed2[key=20:value]': None,
    'mixed_dash[key=key-1:value]': 'value-1',
    'nested_mixed.mixed[key=10:value]': 'hola',
    'mixed_with_childs[key=20:child].value': 'hijo',
    '(k_simple)': 'v_simple',
    '"k_simple"': 'k_simple',
    '(k_simple)(k_simple)': 'v_simplev_simple',
    '"("(k_simple)")"': '(v_simple)',
    '(k_simple)"k_simple"': 'v_simplek_simple',
    '"k_simple"(k_simple)': 'k_simplev_simple',
    '(k_simple)"k_simple""k_simple"': 'v_simplek_simplek_simple',
    '"k_simple"(k_simple)(k_simple)': 'k_simplev_simplev_simple',
    '"k_simple"(k_simple)"k_simple"': 'k_simplev_simplek_simple',
    '(k_simple)"k_simple"(k_simple)': 'v_simplek_simplev_simple',
    '"Forma de pago: "(k_nested1.k_nested2)': 'Forma de pago: v_nested',
    (
        '"Forma de pago: "(k_nested1.k_nested2)" / checkout_id: "'
        '(mixed_with_childs[key=20:child].value)'
    ): 'Forma de pago: v_nested / checkout_id: hijo',
    # with OR
    'k_empty||k_simple': 'v_simple',
    'k_empty||"cadena literal"': 'cadena literal',
    '"val: "(k_simple)||" y "(k_nested1.k_nested2)': 'val: v_simple',
    'selector_or.k1||selector_or.k2||selector_or.k3': 'v3',
    '"Hola"||"Mundo"': 'Hola',
    '"Hola"||k_simple': 'Hola',
    'k_simple||"Hola"': 'v_simple',
    '"Valor: "(k_simple||"Sin valor")': 'Valor: v_simple',
    '"Valor: "(k_simple_bad||"Sin valor")': 'Valor: Sin valor',
    '"Valor: "(k_simple||"Sin valor")||"Valor por defecto"': (
        'Valor: v_simple'
    ),
    '(k_simple_bad||"")||"Valor por defecto"': 'Valor por defecto',
    # with ternary IF
    '((k_simple) = "v_simple" ? (k_nested1.k_nested2) : (array[1]))': (
        'v_nested'
    ),
    '((k_simple) != "no_v_simple" ? (k_nested1.k_nested2) : (array[1]))': (
        'v_nested'
    ),
    '((array[2]) > "2" ? (nested_array.array[1]) : (nested_array.array[2]))': (
        2
    ),
    '((array[1]) < "2" ? (nested_array.array[0]) : (nested_array.array[2]))': (
        3
    ),
    '((mixed_with_childs[key=20:child].value) == "hijo" ? ("V") : ("F"))': (
        'V'
    ),
    '((array) contains "2" ? ("Sí") : ("No"))': 'Sí',
    '((k_simple) contains "simple" ? ("Sí") : ("No"))': 'Sí',
    '((array) length "3" ? ("Sí") : ("No"))': 'Sí',
    '((k_simple) length "8" ? ("Sí") : ("No"))': 'Sí',
    '((k_nested1.k_nested2) length "7" ? ("Sí") : ("No"))': 'No',
    (
        '((k_empty||"cadena literal") = "cadena literal" ? ("String") : '
        '("Valor de k_empty"))'
    ): 'String',
    # nested dictionaries and lists of dictionaries
    'complex_dict.nested.key1': 'value1',
    'complex_dict.nested.key2': 2,
    'complex_dict.nested.key3[1]': 2,
    'complex_dict.list_of_dicts[0].item_key': 'item_value1',
    'complex_dict.list_of_dicts[1].item_key': 'item_value2',
    # invalid selectors
    'complex_dict.non_existent_key': None,
    'complex_dict.': None,
    'complex_dict..nested': None,
    'complex_dict.invalid..key': None,
    # data types
    'numeric_value': 42,
    'empty_string': '',
    'bool_value': True,
    'false_value': False,
    'null_value': None,
    '"numeric_value: "(numeric_value)': 'numeric_value: 42',
    '"empty_string: "(empty_string)': 'empty_string: ',
    '"bool_value: "(bool_value)': 'bool_value: True',
    '"false_value: "(false_value)': 'false_value: False',
    '"null_value: "(null_value)': 'null_value: None',
    # OR with empty values
    'null_value||null_value': None,
    'empty_string||empty_string': None,
    'null_value||"NONE"': 'NONE',
    'empty_string||"EMPTY"': 'EMPTY',
    'false_value||"FALSE"': False,
    (
        '((null_value) is "None" ? ("null_value es null") : '
        '("null_value no es null"))'
    ): 'null_value es null',
    '((numeric_value) > "41" ? ("Mayor a 41") : ("Menor o igual a 41"))': (
        'Mayor a 41'
    ),
    '((bool_value) == "True" ? ("Verdadero") : ("Falso"))': 'Verdadero',
    '((empty_string) == "" ? ("Cadena vacía") : ("Cadena no vacía"))': (
        'Cadena vacía'
    ),
    'list_with_mixed_types[0]': 'text',
    'list_with_mixed_types[1]': 123,
    'list_with_mixed_types[2]': True,
    'list_with_mixed_types[3]': None,
    # JSONPath
    '$.k_simple': 'v_simple',
    '$.k_nested1.k_nested2': 'v_nested',
    '$.array[1]': 2,
    '$.nested_array.array[2]': 3,
    '$.mixed[?(@.key == 20)].value': 'mundo',
    '$.mixed[?(@.key == 999)]': None,
    '$.array[*]': [1, 2, 3],
    '$.mixed[?(@.key > 15)].value': ['mundo', 'chao'],
    '$.mixed_with_childs[?(@.key == 20)].child.value': 'hijo',
    '$.bool_value': True,
    '"k_simple: "($.k_simple)': 'k_simple: v_simple',
    '($.k_simple_bad)||($.k_simple)': 'v_simple',
    '($.k_simple_bad)||"Valor por defecto"': 'Valor por defecto',
    '((($.k_simple_bad)||($.k_simple)) == "v_simple" ? ("V") : ("F")))': 'V',
    '"array[0]: "($.array[0])': 'array[0]: 1',
    '"Elementos > 1 en array: " + str($.array[?(@ > 1)])': (
        'Elementos > 1 en array: [2, 3]'
    ),
    '"nested_array.array[2]: "($.nested_array.array[2])': (
        'nested_array.array[2]: 3'
    ),
    '"mixed[key=20:value]: "($.mixed[?(@.key == 20)].value)': (
        'mixed[key=20:value]: mundo'
    ),
    '"Primer valor en mixed: "($.mixed[0].value)': (
        'Primer valor en mixed: hola'
    ),
    (
        '"Valor anidado y primer valor de array: "($.k_nested1.k_nested2)'
        '" y "($.array[0])'
    ): 'Valor anidado y primer valor de array: v_nested y 1',
    # JMESPath
    'jmespath:k_simple': 'v_simple',
    'jmespath:k_nested1.k_nested2': 'v_nested',
    'jmespath:array[1]': 2,
    'jmespath:nested_array.array[2]': 3,
    'jmespath:mixed[?key == `20`].value': 'mundo',
    'jmespath:mixed[?key == `999`]': None,
    'jmespath:array[*]': [1, 2, 3],
    'jmespath:mixed[?key > `15`].value': ['mundo', 'chao'],
    'jmespath:mixed_with_childs[?key == `20`].child.value': 'hijo',
    'jmespath:bool_value': True,
    '"k_simple: "(jmespath:k_simple)': 'k_simple: v_simple',
    'jmespath:k_simple_bad||jmespath:k_simple': 'v_simple',
    'jmespath:k_simple_bad||"Valor por defecto"': 'Valor por defecto',
    (
        '((jmespath:k_simple_bad||jmespath:k_simple) == "v_simple" ? ("V") : '
        '("F")))'
    ): 'V',
    '"array[0]: "(jmespath:array[0])': 'array[0]: 1',
    '"Elementos > 1 en array: "(jmespath:array[? @ > `1`])': (
        'Elementos > 1 en array: [2, 3]'
    ),
    '"mixed[key=20:value]: "(jmespath:mixed[?key == `20`].value)': (
        'mixed[key=20:value]: mundo'
    ),
    (
        '"Valor anidado y primer valor de array: "'
        '(jmespath:k_nested1.k_nested2)" y "(jmespath:array[0])'
    ): 'Valor anidado y primer valor de array: v_nested y 1',
}


@pytest.mark.parametrize(('selector_id', 'esperado'), LECTURAS.items())
def test_lectura(selector_id: str, esperado: object) -> None:
    """Each selector returns the expected value (in debug mode)."""
    assert selector(DATOS, selector_id, debug=True) == esperado


def test_flags_are_keyword_only() -> None:
    """``force_write`` and ``debug`` can only be passed by name."""
    parameters = inspect.signature(selector).parameters
    for name in ('force_write', 'debug'):
        assert parameters[name].kind is inspect.Parameter.KEYWORD_ONLY


def test_selector_none() -> None:
    """Without a selector, None is returned without reading or writing."""
    datos: dict[str, object] = {}
    assert selector(datos, None) is None
    assert selector(datos, None, 'valor') is None
    assert datos == {}


def test_escritura_crea_llaves_intermedias() -> None:
    """Writing to a path creates the intermediate dictionaries."""
    datos: dict[str, object] = {}
    assert selector(datos, 'new.key', 123, debug=True) is True
    assert selector(datos, 'new.key2', 'value', debug=True) is True
    assert datos == {'new': {'key': 123, 'key2': 'value'}}


def test_escritura_forzada_de_none() -> None:
    """With ``force_write`` None is written (without it, it is a read)."""
    datos: dict[str, object] = {'a': 1}
    assert selector(datos, 'a', None, force_write=True) is True
    assert datos == {'a': None}


def test_escritura_sobre_valor_que_no_es_diccionario() -> None:
    """Writing inside a value that is not a dictionary is not possible."""
    datos: dict[str, object] = {'a': 'texto'}
    assert selector(copy.deepcopy(datos), 'a.b', 1) is False
    with pytest.raises(NotAssignableError):
        selector(copy.deepcopy(datos), 'a.b', 1, debug=True)
    with pytest.raises(NotADictionaryError):
        selector(copy.deepcopy(datos), 'a.b.c', 1, debug=True)


def test_lectura_de_algo_que_no_es_diccionario() -> None:
    """Reading from a non-dictionary returns None, or raises in debug."""
    assert selector([1, 2], 'a') is None
    with pytest.raises(AttributeError):
        selector([1, 2], 'a', debug=True)


def test_lista_dependiente_que_no_es_lista() -> None:
    """A dependent selector on a non-iterable value fails."""
    assert selector({'a': None}, 'a[b=1:c]') is None
    with pytest.raises(TypeError):
        selector({'a': None}, 'a[b=1:c]', debug=True)


def test_if_con_operador_no_soportado() -> None:
    """An IF with an unsupported or inapplicable operator returns None."""
    assert selector(DATOS, '((k_simple) foo "x" ? ("a") : ("b"))') is None
    assert selector(DATOS, '((zero) length "1" ? ("a") : ("b"))') is None
    assert selector(DATOS, '((k_simple) is "algo" ? ("a") : ("b"))') is None
    assert selector(DATOS, '((array) length "x" ? ("a") : ("b"))') is None


def test_if_is_not_none() -> None:
    """The ``is`` operator supports ``not None``."""
    resultado = selector(DATOS, '((zero) is "not None" ? ("sí") : ("no"))')
    assert resultado == 'sí'


def test_selector_vacio_entrega_el_diccionario() -> None:
    """An empty selector in parentheses returns the whole dictionary."""
    datos: dict[str, object] = {'a': 1}
    assert selector(datos, '()') is datos


def test_jmespath_invalido() -> None:
    """An invalid JMESPath query returns None (or raises in debug)."""
    assert selector(DATOS, 'jmespath:[') is None
    with pytest.raises(ValueError, match='Incomplete expression'):
        selector(DATOS, 'jmespath:[', debug=True)


def test_lectura_sin_distinguir_mayusculas() -> None:
    """The case-insensitive read finds the key or returns None."""
    datos = {'TeStKeY': 'TestValue'}
    assert dictionary_read_case_insensitive(datos, 'testkey') == 'TestValue'
    assert dictionary_read_case_insensitive(datos, 'unknown') is None
