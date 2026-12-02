Installation and upgrade
========================

derafu-selector requires Python 3.13 or newer; it is tested on Python 3.13,
3.14 and 3.15.

Install it in a virtual environment with pip:

.. code:: shell

    python3 -m venv venv
    source venv/bin/activate
    pip install derafu-selector

Upgrade it with pip:

.. code:: shell

    pip install derafu-selector --upgrade

The package installs its two dependencies: ``jmespath`` (for ``jmespath:``
queries) and ``jsonpath`` (for ``$.`` queries).
