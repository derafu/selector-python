Installation and upgrade
========================

derafu-selector requires Python 3.14 or newer.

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
