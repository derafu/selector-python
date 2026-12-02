Development environment
=======================

Clone the repository and create the development environment with the newest
Python, 3.15 (any supported version works):

.. code:: shell

    git clone https://github.com/derafu/selector-python.git
    cd selector-python
    make install-dev PYTHON=python3.15

``make install-dev`` creates ``venv/`` with the library in editable mode and
the development tools, pinned in the ``dev`` group of ``pyproject.toml``.
The environment is reinstalled when ``pyproject.toml`` changes.

Commands
--------

====================  ===========================================================
Command               Description
====================  ===========================================================
``make check``        Runs every check: ``make lint``, ``make typecheck`` and
                      ``make test``. CI runs it on Python 3.13, 3.14 and 3.15 on
                      every push and pull request.
``make lint``         Ruff (lint).
``make typecheck``    mypy and pyright, both in strict mode.
``make test``         pytest.
``make docs``         Builds this documentation in ``docs/_build/html``. Any
                      warning, including a reference that cannot be resolved,
                      fails the build.
``make build``        Builds the package in ``dist/`` and checks it with
                      ``twine check --strict``.
``make clean``        Removes caches and build outputs.
====================  ===========================================================

Code standards
--------------

- Every function, class and module has a docstring, in English, with its
  parameters (``:param:``), result (``:return:``) and exceptions
  (``:raises:``).
- The code is fully typed: mypy and pyright run in strict mode.
- Errors are not silenced with ``# noqa``, ``# type: ignore`` or similar
  comments, nor by relaxing the configuration: they are fixed in the code.

``typings/jsonpath.pyi`` provides the type stubs for ``jsonpath``, which
ships without them.
