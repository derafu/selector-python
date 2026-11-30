derafu-selector - Documentation
===============================

.. image:: https://badge.fury.io/py/derafu-selector.svg
    :target: https://pypi.org/project/derafu-selector
.. image:: https://img.shields.io/pypi/status/derafu-selector.svg
    :target: https://pypi.org/project/derafu-selector
.. image:: https://img.shields.io/pypi/pyversions/derafu-selector.svg
    :target: https://pypi.org/project/derafu-selector
.. image:: https://img.shields.io/pypi/l/derafu-selector.svg
    :target: https://github.com/derafu/selector-python/blob/main/LICENSE

Welcome to the documentation of derafu-selector.

derafu-selector reads values from dictionaries (and writes values into
them) using *selectors*: short strings such as ``customer.name``,
``items[0].price`` or ``customer.email||"no email"``. A selector can be
stored in a configuration file or a database, so the way data is extracted
from a JSON document can change without changing code.

It supports nested keys, list elements, lookups in lists of dictionaries,
literal strings and concatenation, alternatives, a ternary IF, and JSONPath
and JMESPath queries. The library is typed and does not depend on Django.

.. toctree::
   :titlesonly:

   gettingstarted.index
   dev.index

.. toctree::
   :maxdepth: 2
   :caption: API reference:

   modules

Links
-----

- `Derafu website <https://www.derafu.org>`_
- `Source code on GitHub <https://github.com/derafu/selector-python>`_
- `Package on PyPI <https://pypi.org/project/derafu-selector>`_

Indices and tables
------------------

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
