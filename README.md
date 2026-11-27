# derafu-selector

Read and write dictionaries using selectors. The library does not depend on
Django.

Requires Python 3.14.

## Installation

```sh
pip install "derafu-selector @ git+https://github.com/derafu/selector-python.git"
```

## Usage

```python
from derafu_selector import selector

data = {'emisor': {'rut': 76192083, 'nombre': 'ACME'}, 'tipo': 33}

selector(data, 'emisor.rut')                  # 76192083
selector(data, 'emisor.giro||"no activity"')  # 'no activity'
selector(data, 'emisor.giro', 'Services')     # True: writes the value
```

Without `value` it reads: it returns the value, or `None` if it could not be
read. With `value` it writes: it returns `True` or `False`. With `debug=True`
the exceptions are raised instead of returning `None` or `False`.

## Selectors

| Form | Example |
|---|---|
| Simple and nested key | `a`, `a.b.c` |
| Element of a list | `list[1]` |
| Element of a list of dictionaries matched by another key | `list[key=value:result_key]` |
| Quoted strings and concatenation | `"Total: "(a.b)` |
| Alternatives (the first non-empty value) | `a\|\|b\|\|"default"` |
| Ternary IF | `((a) = "x" ? (b) : (c))` |
| JSONPath | `$.a.b` |
| JMESPath | `jmespath:a.b` |

IF operators: `=`, `==`, `!=`, `<>`, `>`, `>=`, `<`, `<=`, `contains`,
`length` and `is` (`"None"` or `"not None"`).

It also includes `dictionary_read_case_insensitive()`, which reads a key
ignoring upper and lower case.

## Development

```sh
make install-dev PYTHON=python3.14   # creates venv/ with the library and tools
make check                           # ruff, formatting, mypy, pyright and pytest
```

`typings/jsonpath.pyi` provides the type stubs for `jsonpath`, which ships
without them.

## License

MIT. See [LICENSE](LICENSE).
