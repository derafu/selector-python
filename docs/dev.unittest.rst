Unit tests
==========

The tests use pytest and are in ``tests/``. They do not need any
configuration or external service.

Run all the tests from the root of the project:

.. code:: shell

    make test

To run a single test, or the tests whose name matches an expression, call
pytest from the environment:

.. code:: shell

    venv/bin/pytest tests/test_selector.py::test_selector_none
    venv/bin/pytest -k jmespath

The tests in ``tests/test_selector.py`` cover:

- ``test_lectura``: every form of the selector syntax (keys, lists,
  lookups, strings, alternatives, IF, JSONPath and JMESPath), one case per
  selector, run in debug mode.
- Writing: creation of intermediate keys, ``force_write`` and writes on
  values that are not dictionaries.
- Errors: reading from values that are not dictionaries, lookups on values
  that are not lists, unsupported IF operators and invalid JMESPath
  queries, with and without ``debug``.
- The public contract: ``force_write`` and ``debug`` are keyword-only.
- ``dictionary_read_case_insensitive()``.
