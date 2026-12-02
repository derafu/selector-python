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

DATA: dict[str, object] = {
    'zero': 0,
    'k_simple': 'v_simple',
    'k_nested1': {'k_nested2': 'v_nested'},
    'k_nested1p': {'k_nested2p': {'k_nested3p': 'v_nested'}},
    'array': [1, 2, 3],
    'nested_array': {'array': [1, 2, 3]},
    'mixed': [
        {'key': 10, 'value': 'hello'},
        {'key': 20, 'value': 'world'},
        {'key': 30, 'value': 'bye'},
    ],
    'nested_mixed': {'mixed': [{'key': 10, 'value': 'hello'}]},
    'mixed_with_childs': [{'key': 20, 'child': {'value': 'child'}}],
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

READS: dict[str, object] = {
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
    'mixed[key=20:value]': 'world',
    'mixed2[key=20:value]': None,
    'mixed_dash[key=key-1:value]': 'value-1',
    'nested_mixed.mixed[key=10:value]': 'hello',
    'mixed_with_childs[key=20:child].value': 'child',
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
    '"Payment method: "(k_nested1.k_nested2)': 'Payment method: v_nested',
    (
        '"Payment method: "(k_nested1.k_nested2)" / checkout_id: "'
        '(mixed_with_childs[key=20:child].value)'
    ): 'Payment method: v_nested / checkout_id: child',
    # with OR
    'k_empty||k_simple': 'v_simple',
    'k_empty||"literal string"': 'literal string',
    '"val: "(k_simple)||" and "(k_nested1.k_nested2)': 'val: v_simple',
    'selector_or.k1||selector_or.k2||selector_or.k3': 'v3',
    '"Hello"||"World"': 'Hello',
    '"Hello"||k_simple': 'Hello',
    'k_simple||"Hello"': 'v_simple',
    '"Value: "(k_simple||"No value")': 'Value: v_simple',
    '"Value: "(k_simple_bad||"No value")': 'Value: No value',
    '"Value: "(k_simple||"No value")||"Default value"': (
        'Value: v_simple'
    ),
    '(k_simple_bad||"")||"Default value"': 'Default value',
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
    '((mixed_with_childs[key=20:child].value) == "child" ? ("V") : ("F"))': (
        'V'
    ),
    '((array) contains "2" ? ("Yes") : ("No"))': 'Yes',
    '((k_simple) contains "simple" ? ("Yes") : ("No"))': 'Yes',
    '((array) length "3" ? ("Yes") : ("No"))': 'Yes',
    '((k_simple) length "8" ? ("Yes") : ("No"))': 'Yes',
    '((k_nested1.k_nested2) length "7" ? ("Yes") : ("No"))': 'No',
    (
        '((k_empty||"literal string") = "literal string" ? ("String") : '
        '("Value of k_empty"))'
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
        '((null_value) is "None" ? ("null_value is null") : '
        '("null_value is not null"))'
    ): 'null_value is null',
    '((numeric_value) > "41" ? ("Greater than 41") : ("At most 41"))': (
        'Greater than 41'
    ),
    '((bool_value) == "True" ? ("Yes") : ("No"))': 'Yes',
    '((empty_string) == "" ? ("Empty string") : ("Non-empty string"))': (
        'Empty string'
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
    '$.mixed[?(@.key == 20)].value': 'world',
    '$.mixed[?(@.key == 999)]': None,
    '$.array[*]': [1, 2, 3],
    '$.mixed[?(@.key > 15)].value': ['world', 'bye'],
    '$.mixed_with_childs[?(@.key == 20)].child.value': 'child',
    '$.bool_value': True,
    '"k_simple: "($.k_simple)': 'k_simple: v_simple',
    '($.k_simple_bad)||($.k_simple)': 'v_simple',
    '($.k_simple_bad)||"Default value"': 'Default value',
    '((($.k_simple_bad)||($.k_simple)) == "v_simple" ? ("V") : ("F")))': 'V',
    '"array[0]: "($.array[0])': 'array[0]: 1',
    '"Elements > 1 in array: " + str($.array[?(@ > 1)])': (
        'Elements > 1 in array: [2, 3]'
    ),
    '"nested_array.array[2]: "($.nested_array.array[2])': (
        'nested_array.array[2]: 3'
    ),
    '"mixed[key=20:value]: "($.mixed[?(@.key == 20)].value)': (
        'mixed[key=20:value]: world'
    ),
    '"First value in mixed: "($.mixed[0].value)': (
        'First value in mixed: hello'
    ),
    (
        '"Nested value and first value of array: "($.k_nested1.k_nested2)'
        '" and "($.array[0])'
    ): 'Nested value and first value of array: v_nested and 1',
    # JMESPath
    'jmespath:k_simple': 'v_simple',
    'jmespath:k_nested1.k_nested2': 'v_nested',
    'jmespath:array[1]': 2,
    'jmespath:nested_array.array[2]': 3,
    'jmespath:mixed[?key == `20`].value': 'world',
    'jmespath:mixed[?key == `999`]': None,
    'jmespath:array[*]': [1, 2, 3],
    'jmespath:mixed[?key > `15`].value': ['world', 'bye'],
    'jmespath:mixed_with_childs[?key == `20`].child.value': 'child',
    'jmespath:bool_value': True,
    '"k_simple: "(jmespath:k_simple)': 'k_simple: v_simple',
    'jmespath:k_simple_bad||jmespath:k_simple': 'v_simple',
    'jmespath:k_simple_bad||"Default value"': 'Default value',
    (
        '((jmespath:k_simple_bad||jmespath:k_simple) == "v_simple" ? ("V") : '
        '("F")))'
    ): 'V',
    '"array[0]: "(jmespath:array[0])': 'array[0]: 1',
    '"Elements > 1 in array: "(jmespath:array[? @ > `1`])': (
        'Elements > 1 in array: [2, 3]'
    ),
    '"mixed[key=20:value]: "(jmespath:mixed[?key == `20`].value)': (
        'mixed[key=20:value]: world'
    ),
    (
        '"Nested value and first value of array: "'
        '(jmespath:k_nested1.k_nested2)" and "(jmespath:array[0])'
    ): 'Nested value and first value of array: v_nested and 1',
}


@pytest.mark.parametrize(('selector_id', 'expected'), READS.items())
def test_read(selector_id: str, expected: object) -> None:
    """Each selector returns the expected value (in debug mode)."""
    assert selector(DATA, selector_id, debug=True) == expected


def test_flags_are_keyword_only() -> None:
    """``force_write`` and ``debug`` can only be passed by name."""
    parameters = inspect.signature(selector).parameters
    for name in ('force_write', 'debug'):
        assert parameters[name].kind is inspect.Parameter.KEYWORD_ONLY


def test_selector_none() -> None:
    """Without a selector, None is returned without reading or writing."""
    data: dict[str, object] = {}
    assert selector(data, None) is None
    assert selector(data, None, 'value') is None
    assert data == {}


def test_write_creates_intermediate_keys() -> None:
    """Writing to a path creates the intermediate dictionaries."""
    data: dict[str, object] = {}
    assert selector(data, 'new.key', 123, debug=True) is True
    assert selector(data, 'new.key2', 'value', debug=True) is True
    assert data == {'new': {'key': 123, 'key2': 'value'}}


def test_forced_write_of_none() -> None:
    """With ``force_write`` None is written (without it, it is a read)."""
    data: dict[str, object] = {'a': 1}
    assert selector(data, 'a', None, force_write=True) is True
    assert data == {'a': None}


def test_write_on_non_dictionary_value() -> None:
    """Writing inside a value that is not a dictionary is not possible."""
    data: dict[str, object] = {'a': 'text'}
    assert selector(copy.deepcopy(data), 'a.b', 1) is False
    with pytest.raises(NotAssignableError):
        selector(copy.deepcopy(data), 'a.b', 1, debug=True)
    with pytest.raises(NotADictionaryError):
        selector(copy.deepcopy(data), 'a.b.c', 1, debug=True)


def test_read_from_non_dictionary() -> None:
    """Reading from a non-dictionary returns None, or raises in debug."""
    assert selector([1, 2], 'a') is None
    with pytest.raises(AttributeError):
        selector([1, 2], 'a', debug=True)


def test_dependent_lookup_on_non_list() -> None:
    """A dependent selector on a non-iterable value fails."""
    assert selector({'a': None}, 'a[b=1:c]') is None
    with pytest.raises(TypeError):
        selector({'a': None}, 'a[b=1:c]', debug=True)


def test_if_with_unsupported_operator() -> None:
    """An IF with an unsupported or inapplicable operator returns None."""
    assert selector(DATA, '((k_simple) foo "x" ? ("a") : ("b"))') is None
    assert selector(DATA, '((zero) length "1" ? ("a") : ("b"))') is None
    assert (
        selector(DATA, '((k_simple) is "something" ? ("a") : ("b"))') is None
    )
    assert selector(DATA, '((array) length "x" ? ("a") : ("b"))') is None


def test_if_is_not_none() -> None:
    """The ``is`` operator supports ``not None``."""
    result = selector(DATA, '((zero) is "not None" ? ("yes") : ("no"))')
    assert result == 'yes'


def test_empty_selector_returns_dictionary() -> None:
    """An empty selector in parentheses returns the whole dictionary."""
    data: dict[str, object] = {'a': 1}
    assert selector(data, '()') is data


def test_invalid_jmespath() -> None:
    """An invalid JMESPath query returns None (or raises in debug)."""
    assert selector(DATA, 'jmespath:[') is None
    with pytest.raises(ValueError, match='Incomplete expression'):
        selector(DATA, 'jmespath:[', debug=True)


def test_case_insensitive_read() -> None:
    """The case-insensitive read finds the key or returns None."""
    data = {'TeStKeY': 'TestValue'}
    assert dictionary_read_case_insensitive(data, 'testkey') == 'TestValue'
    assert dictionary_read_case_insensitive(data, 'unknown') is None
